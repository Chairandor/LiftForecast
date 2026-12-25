const {normalizeProfile} = require('../../preferences')

const LABELS = {A: '客梯 A', B: '客梯 B', C: '货梯 C'}
const STATES = {IDLE: '空闲', LOADING: '停站', MOVING: '运行中', FAILED: '暂停服务'}
const DIRECTIONS = {up: '↑ 上行', down: '↓ 下行', none: ''}
const FREIGHT_HOURS = '工作日 08:00–14:00 开放'
const JOURNEY_MODES = ['A', 'B', 'C', 'stairs']
const SERVICE_POLICY = 'Parity'

function requiredCar(profile) {
  const floor = Math.max(profile.floor, profile.destination)
  if (floor <= 2 || SERVICE_POLICY === 'Base') return null
  return SERVICE_POLICY === 'Parity' ? (floor % 2 ? 'A' : 'B') : (floor >= 8 ? 'A' : 'B')
}
const MAX_HIDDEN_WAIT_SECONDS = 30
const MIN_QUICK_JOURNEYS = 3
const QUICK_JOURNEY_SECONDS = 120
const QUICK_JOURNEY_EXIT_SECONDS = 125
const RECOMMENDATION_GAIN_SECONDS = 30

function clock(seconds) {
  const hours = String(Math.floor(seconds / 3600)).padStart(2, '0')
  const minutes = String(Math.floor(seconds / 60) % 60).padStart(2, '0')
  return hours + ':' + minutes
}

function duration(seconds) {
  const minutes = Math.floor(seconds / 60)
  const remainder = seconds % 60
  if (!minutes) return remainder + ' 秒'
  return minutes + ' 分' + (remainder ? ' ' + remainder + ' 秒' : '')
}

function journeyOptions(prediction, cars) {
  if (!Array.isArray(prediction) || prediction.length !== 5) return []
  return JOURNEY_MODES.map((id, index) => {
    const stairs = id === 'stairs'
    const car = cars.find(item => item.id === id)
    const estimate = prediction[index + 1]
    const valid = Array.isArray(estimate) && estimate.length === 2
      && estimate.every(value => Number.isInteger(value) && value >= 0) && estimate[1] <= estimate[0]
    const available = valid && (stairs || (car && !car.availability))
    return {
      id,
      title: stairs ? '楼梯' : LABELS[id],
      totalSeconds: available ? estimate[0] : null,
      total: available ? duration(estimate[0]) : '',
      wait: available && !stairs && estimate[1] > MAX_HIDDEN_WAIT_SECONDS
        ? '（等梯 ' + duration(estimate[1]) + '）' : '',
      status: available ? '' : (car && car.availability) || '暂待估算',
    }
  })
}

function journeyAdvice(options, previous) {
  const ranked = options.filter(option => option.totalSeconds !== null)
    .sort((a, b) => a.totalSeconds - b.totalSeconds)
  if (!ranked.length) return {kind: 'pending', text: '暂时无法估算用时'}

  const quickLimit = previous && previous.kind === 'clear' ? QUICK_JOURNEY_EXIT_SECONDS : QUICK_JOURNEY_SECONDS
  if (ranked.length >= MIN_QUICK_JOURNEYS && ranked[MIN_QUICK_JOURNEYS - 1].totalSeconds <= quickLimit) {
    return {kind: 'clear', text: '当前出行畅通，祝您一路顺风'}
  }

  const fastest = ranked[0]
  const incumbent = previous && ranked.find(option => option.id === previous.id)
  const recommended = incumbent && incumbent.totalSeconds - fastest.totalSeconds < RECOMMENDATION_GAIN_SECONDS
    ? incumbent : fastest
  return {
    kind: 'recommended',
    id: recommended.id,
    text: recommended.id === 'stairs' ? '建议走楼梯' : '建议乘坐' + recommended.title,
  }
}

function residentView(groups, profile, campusSecond) {
  const index = groups.findIndex(group => group.id === profile.cohort)
  const selected = groups[index]
  const lesson = selected && selected.courses.find(course => course.start >= campusSecond)
  const labels = groups.map(group => group.year + ' 级 · ' + group.label)
  return {
    groupLabels: ['未选择'].concat(labels),
    groupIndex: index + 1,
    groupLabel: labels[index] || (profile.cohort ? '已保存' : '未选择'),
    courseHint: lesson ? '下节课 ' + clock(lesson.start) + ' · 从 ' + lesson.portal + ' 楼出楼' : '',
  }
}

function crowdView(car) {
  const hasLoadLimits = Number.isFinite(car.loadShare) && car.kgLimit > 0 && car.areaLimit > 0
  const ratio = hasLoadLimits ? car.loadShare
    : car.capacity > 0 && car.occupancy >= 0 ? car.occupancy / car.capacity : null
  const full = hasLoadLimits ? car.full : ratio >= 1
  if (full) return {label: '满员', level: 'full'}
  if (ratio === null) return null
  if (ratio >= .8) return {label: '拥挤', level: 'crowded'}
  if (ratio >= .5) return {label: '略拥挤', level: 'moderate'}
  return {label: '宽松', level: 'roomy'}
}

function cabinView(car) {
  const cabin = car.cabin
  if (!cabin || typeof cabin.doorOpen !== 'boolean' || !Array.isArray(cabin.people)) return null
  return {
    doorOpen: cabin.doorOpen,
    people: cabin.people.filter(pose => Array.isArray(pose) && pose.length === 4 && pose.every(Number.isFinite)),
  }
}

function carView(car, approach, freightOpen, usesSecondFloor, assignedCar) {
  const outOfService = car.state === 'FAILED'
  const freight = car.id === 'C'
  const policyBlocked = !freight && assignedCar && car.id !== assignedCar
  const canBoard = !outOfService && !policyBlocked && (!freight || (freightOpen && !usesSecondFloor))
  const movement = outOfService ? '' : DIRECTIONS[car.direction] || STATES[car.state] || '状态未知'
  const serviceNote = policyBlocked ? '当前分流方案不服务该行程' : !freight ? '' : usesSecondFloor ? '货梯不在 2 楼停靠'
    : freightOpen ? FREIGHT_HOURS : '暂不载客 · ' + FREIGHT_HOURS
  let arrival = ''
  if (canBoard && approach) {
    if (approach.atFloor) arrival = '已到出发楼层'
    else if (approach.stopsBefore === 0) arrival = '到这里前无需停靠'
    else if (approach.stopsBefore > 0) arrival = '到这里前还会停 ' + approach.stopsBefore + ' 层'
    else if (car.state === 'IDLE') arrival = '待命，可到梯厅呼叫'
    else arrival = '到站时间待定'
  }
  return {
    id: car.id, title: LABELS[car.id],
    floor: car.floor > 0 ? car.floor + ' 楼' : '楼层未知',
    movement,
    crowd: canBoard ? crowdView(car) : null,
    availability: policyBlocked ? '分流限制' : outOfService ? STATES.FAILED : !canBoard ? (usesSecondFloor ? '不停 2 楼' : '暂不载客') : '',
    arrival,
    serviceNote,
    cabin: cabinView(car),
  }
}

function viewState(frame, saved, previousAdvice) {
  const profile = normalizeProfile(saved)
  const atDestination = profile.floor === profile.destination
  const view = {
    profile, floorIndex: profile.floor - 1, destinationIndex: profile.destination - 1,
    advice: atDestination ? '你已在目的楼层' : '',
    recommendedId: '',
    cars: [], journeyOptions: [], journeyAdvice: null,
  }
  if (!frame) return view
  const here = frame.floors.find(record => record.floor === profile.floor)
  if (!here) return view
  const usesSecondFloor = profile.floor === 2 || profile.destination === 2
  const canUseFreight = frame.freightOpen && !usesSecondFloor
  const up = profile.destination > profile.floor
  const chosen = canUseFreight ? (up ? here.adviceUp : here.adviceDown)
    : (up ? here.passengerUp : here.passengerDown)
  const cars = frame.cars.map((car, index) => carView(car, here.approaches[index], frame.freightOpen, usesSecondFloor, requiredCar(profile)))
  const prediction = !atDestination && !frame.stale && Array.isArray(here.journeys)
    ? here.journeys[profile.destination - 1] : null
  const options = journeyOptions(prediction, cars)
  const route = [frame.runId, profile.floor, profile.destination].join('/')
  const previous = previousAdvice && previousAdvice.route === route ? previousAdvice : null
  const summary = options.length
    ? {...journeyAdvice(options, previous), route} : null
  const legacyRecommendation = !atDestination && !frame.stale && cars[chosen] && !cars[chosen].availability ? cars[chosen] : null
  const peak = !frame.stale && frame.nextPeak
  return Object.assign(view, {
    hasFrame: true, stale: Boolean(frame.stale), cars,
    journeyOptions: options, journeyAdvice: summary,
    advice: atDestination ? '你已在目的楼层' : frame.stale ? ''
      : summary ? summary.text : legacyRecommendation ? '建议乘坐' + legacyRecommendation.title : '暂无可推荐的电梯',
    recommendedId: summary ? summary.id || '' : legacyRecommendation ? legacyRecommendation.id : '',
    localQueue: !frame.stale && here.passengerQueue > 0 ? '本层有 ' + here.passengerQueue + ' 人等客梯' : '',
    busyNow: !frame.stale && Boolean(frame.currentPeak),
    nextPeak: peak ? {
      day: peak.weekday && peak.weekday !== frame.weekday ? peak.weekday : '今天',
      timeRange: clock(peak.start) + '–' + clock(peak.end),
    } : null,
  })
}

module.exports = {residentView, viewState}
