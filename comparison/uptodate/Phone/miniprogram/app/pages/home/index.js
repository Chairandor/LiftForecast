const {FLOORS, readProfile, writeProfile, readEndpoint} = require('../../preferences')
const {viewState} = require('./view-state')

const REFRESH_MS = 2000

Page({
  data: {floorOptions: FLOORS.map(floor => floor + ' 楼'), view: viewState(null),
    loading: true, activeCar: null, cabinOpen: false, endpoint: ''},

  onLoad() {
    this.generation = 0
  },

  onShow() {
    this.profile = readProfile()
    const endpoint = readEndpoint()
    if (endpoint !== this.endpoint) {
      this.frame = null
      this.endpoint = endpoint
      this.setData({endpoint})
    }
    this.present()
    this.restart()
  },

  onHide() {
    this.stopPolling()
  },

  onUnload() {
    this.stopPolling()
  },

  onPullDownRefresh() {
    this.restart()
    wx.stopPullDownRefresh()
  },

  stopPolling() {
    this.generation++
    clearTimeout(this.timer)
    if (this.request) this.request.abort()
    this.request = null
  },

  restart() {
    this.stopPolling()
    this.setData({loading: true})
    this.refresh(this.generation)
  },

  refresh(generation) {
    this.request = wx.request({
      url: this.endpoint + '/api/state',
      timeout: 4000,
      success: response => {
        if (generation !== this.generation) return
        const frame = response.data
        if (response.statusCode === 200 && frame && frame.version === 1
          && Array.isArray(frame.floors) && Array.isArray(frame.cars)) {
          this.frame = frame
        } else {
          this.markUnavailable()
        }
        this.present()
      },
      fail: () => {
        if (generation !== this.generation) return
        this.markUnavailable()
        this.present()
      },
      complete: () => {
        if (generation !== this.generation) return
        this.request = null
        this.setData({loading: false})
        this.timer = setTimeout(() => this.refresh(generation), REFRESH_MS)
      },
    })
  },

  markUnavailable() {
    if (this.frame) this.frame = {...this.frame, stale: true}
  },

  present() {
    const view = viewState(this.frame, this.profile, this.data.view.journeyAdvice)
    const activeId = this.data.activeCar && this.data.activeCar.id
    const activeCar = view.cars.find(car => car.id === (this.selectedCar || view.recommendedId))
      || view.cars.find(car => car.id === activeId) || view.cars[0]
    this.setData({view, activeCar: activeCar || null})
  },

  selectCar(event) {
    this.selectedCar = event.currentTarget.dataset.car
    this.present()
  },

  toggleCabin() {
    this.setData({cabinOpen: !this.data.cabinOpen})
  },

  saveProfile(change) {
    this.profile = writeProfile({...this.profile, ...change})
    this.present()
  },

  changeFloor(event) {
    this.saveProfile({floor: FLOORS[Number(event.detail.value)]})
  },

  changeDestination(event) {
    this.saveProfile({destination: FLOORS[Number(event.detail.value)]})
  },

  openSettings() {
    const profiles = this.frame && this.frame.profiles
    const campusSecond = this.frame && !this.frame.stale ? this.frame.campusSecond : undefined
    wx.navigateTo({
      url: '/pages/settings/index',
      success: result => result.eventChannel.emit('residents', {profiles, campusSecond}),
    })
  },
})
