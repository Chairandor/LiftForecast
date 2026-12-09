const FLOORS = Array.from({length: 12}, (_, index) => index + 1)
const DEFAULT_PROFILE = {cohort: '', floor: 1, destination: 3}
const DEFAULT_ENDPOINT = 'http://127.0.0.1:8765'
const PROFILE_KEY = 'liftforecast.profile'
const ENDPOINT_KEY = 'liftforecast.endpoint'

function normalizeProfile(raw) {
  const saved = raw || {}
  return {
    cohort: typeof saved.cohort === 'string' ? saved.cohort : '',
    floor: FLOORS.includes(saved.floor) ? saved.floor : DEFAULT_PROFILE.floor,
    destination: FLOORS.includes(saved.destination) ? saved.destination : DEFAULT_PROFILE.destination,
  }
}

function readProfile() {
  return normalizeProfile(wx.getStorageSync(PROFILE_KEY))
}

function writeProfile(profile) {
  const normalized = normalizeProfile(profile)
  wx.setStorageSync(PROFILE_KEY, normalized)
  return normalized
}

function readEndpoint() {
  return wx.getStorageSync(ENDPOINT_KEY) || DEFAULT_ENDPOINT
}

function writeEndpoint(endpoint) {
  wx.setStorageSync(ENDPOINT_KEY, endpoint)
}

module.exports = {FLOORS, normalizeProfile, readProfile, writeProfile, readEndpoint, writeEndpoint}
