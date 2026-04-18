const location = require('../../utils/location.js');

Component({
  properties: {
    size: {
      type: String,
      value: '88rpx'
    }
  },

  data: {
    loading: false
  },

  methods: {
    async onTap() {
      this.setData({ loading: true });
      try {
        const res = await location.getCurrentLocation();
        this.triggerEvent('locationchange', res);
        this.setData({ loading: false });
      } catch (err) {
        this.setData({ loading: false });
        this.triggerEvent('locationerror', err);
      }
    }
  }
});
