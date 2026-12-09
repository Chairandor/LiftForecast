const {readProfile, writeProfile, readEndpoint, writeEndpoint} = require('../../preferences')
const {residentView} = require('../home/view-state')

Page({
  data: {resident: residentView([], {}), groupsReady: false,
    serviceOpen: false, endpointInput: '', inputError: ''},

  onLoad() {
    this.profile = readProfile()
    this.groups = []
    this.setData({endpointInput: readEndpoint()})
    this.presentResident()
    const channel = this.getOpenerEventChannel()
    if (!channel || typeof channel.on !== 'function') return
    channel.on('residents', ({profiles, campusSecond}) => {
      this.groups = Array.isArray(profiles) ? profiles : []
      this.campusSecond = campusSecond
      this.presentResident()
    })
  },

  presentResident() {
    this.setData({resident: residentView(this.groups, this.profile, this.campusSecond),
      groupsReady: this.groups.length > 0})
  },

  changeGroup(event) {
    const group = this.groups[Number(event.detail.value) - 1]
    this.profile = writeProfile(group ? {...this.profile, cohort: group.id, floor: group.floor}
      : {...this.profile, cohort: ''})
    this.presentResident()
  },

  toggleService() {
    this.setData({serviceOpen: !this.data.serviceOpen})
  },

  updateEndpoint(event) {
    this.setData({endpointInput: event.detail.value, inputError: ''})
  },

  saveEndpoint() {
    const endpoint = this.data.endpointInput.trim().replace(/\/+$/, '')
    if (!/^https?:\/\/[^\s/?#]+$/.test(endpoint)) {
      this.setData({inputError: '请输入以 http:// 或 https:// 开头的服务地址'})
      return
    }
    writeEndpoint(endpoint)
    this.setData({endpointInput: endpoint, inputError: '', serviceOpen: false})
    wx.showToast({title: '已保存', icon: 'success'})
  },
})
