const {createCabinRenderer} = require('./renderer')

Component({
  properties: {
    endpoint: String,
    car: String,
    frame: {type: Object, value: null},
  },
  data: {status: 'loading'},
  observers: {
    'car,frame': function (car, frame) {
      if (this.renderer) this.renderer.draw(car, frame)
    },
  },
  lifetimes: {
    ready() {
      this.active = true
      this.initialize()
    },
    detached() {
      this.active = false
      if (this.request) this.request.abort()
      if (this.renderer) this.renderer.dispose()
      this.renderer = null
    },
  },
  pageLifetimes: {
    resize() {
      if (this.renderer) {
        this.readCanvas(() => this.renderer.draw(this.data.car, this.data.frame))
      }
    },
  },
  methods: {
    readCanvas(callback) {
      this.createSelectorQuery().select('#cabin-canvas').fields({node: true, size: true}, (result) => {
        if (!this.active) return
        if (!result || !result.node || !result.width || !result.height) {
          this.setData({status: 'unsupported'})
          return
        }
        const info = wx.getWindowInfo ? wx.getWindowInfo() : wx.getSystemInfoSync()
        const ratio = Math.min(info.pixelRatio || 1, 2)
        const width = Math.round(result.width * ratio)
        const height = Math.round(result.height * ratio)
        if (result.node.width !== width) result.node.width = width
        if (result.node.height !== height) result.node.height = height
        callback(result.node)
      }).exec()
    },

    initialize() {
      this.readCanvas((canvas) => {
        try {
          this.gl = canvas.getContext('webgl', {alpha: false, antialias: true, preserveDrawingBuffer: true})
        } catch (error) {
          this.gl = null
        }
        if (this.gl) this.loadScene()
        else this.setData({status: 'unsupported'})
      })
    },

    loadScene() {
      if (this.request || !this.gl) return
      this.setData({status: 'loading'})
      this.request = wx.request({
        url: this.data.endpoint + '/api/cabin-scene',
        timeout: 6000,
        success: ({statusCode, data}) => {
          if (!this.active) return
          if (statusCode !== 200 || !data || data.version !== 1 || !data.cabins || !Array.isArray(data.figure)) {
            this.setData({status: 'unavailable'})
            return
          }
          try {
            this.renderer = createCabinRenderer(this.gl, data)
            this.renderer.draw(this.data.car, this.data.frame)
            this.setData({status: 'ready'})
          } catch (error) {
            if (this.renderer) this.renderer.dispose()
            this.renderer = null
            this.setData({status: 'unavailable'})
          }
        },
        fail: () => {
          if (this.active) this.setData({status: 'unavailable'})
        },
        complete: () => { this.request = null },
      })
    },
  },
})
