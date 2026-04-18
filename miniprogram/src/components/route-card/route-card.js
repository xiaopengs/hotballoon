Component({
  properties: {
    route: {
      type: Object,
      value: {}
    },
    showDistance: {
      type: Boolean,
      value: true
    }
  },

  data: {
    routeTypes: {
      cycling: { color: '#1565C0', name: '骑行' },
      hiking: { color: '#2E7D32', name: '徒步' }
    }
  },

  methods: {
    onTap() {
      this.triggerEvent('tap', this.data.route);
    }
  }
});
