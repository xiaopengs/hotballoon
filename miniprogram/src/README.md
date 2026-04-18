# HotBalloon 微信小程序

热气球 - 发现身边的骑行和徒步路线

## 技术栈

- **框架**：微信小程序原生开发（WXML + WXSS + JS）
- **UI 组件**：Vant Weapp
- **地图**：腾讯地图小程序 SDK
- **状态管理**：原生 globalData + 事件总线
- **网络请求**：原生 wx.request

## 项目结构

```
miniprogram/
├── app.js              # 应用入口
├── app.json            # 全局配置
├── app.wxss            # 全局样式
├── pages/
│   ├── index/          # 首页（地图 + 路线）
│   ├── route-detail/   # 路线详情页
│   └── nearby/         # 附近路线列表
├── components/
│   ├── route-card/     # 路线卡片组件
│   └── location-button/ # 定位按钮组件
├── utils/
│   ├── api.js          # API 封装
│   ├── location.js     # 定位封装
│   └── gpx.js          # GPX 解析
└── styles/
    └── variables.wxss  # 样式变量
```

## 快速开始

### 1. 下载源码

```bash
git clone <repo>
cd miniprogram
```

### 2. 安装依赖

在微信开发者工具中：
1. 打开项目
2. 点击「工具」→「构建 npm」
3. 或者在项目根目录执行：

```bash
npm install
```

### 3. 安装 Vant Weapp

```bash
npm i @vant/weapp -S
```

然后在微信开发者工具中执行「工具」→「构建 npm」。

### 4. 配置 AppID

1. 登录 [微信公众平台](https://mp.weixin.qq.com/)
2. 注册或登录小程序
3. 获取 AppID
4. 在微信开发者工具中：「项目」→「导入项目」→ 填写 AppID

### 5. 配置腾讯地图 Key

1. 登录 [腾讯位置服务控制台](https://lbs.qq.com/)
2. 创建应用，获取 Key
3. 修改 `utils/location.js` 中的 `key`：

```javascript
const qqmapsdk = new QQMapWX({
  key: '你的腾讯地图Key'
});
```

### 6. 配置服务器域名

在微信公众平台后台：「开发」→「开发管理」→「开发设置」→「服务器域名」

添加 request 合法域名：
- `https://thinkspc.fun`

## 页面说明

### 首页 (pages/index)
- 全屏地图展示附近路线
- 顶部类型筛选（全部/骑行/徒步）
- 点击标记查看路线预览
- 右下角定位按钮
- 底部面板显示路线详情

### 路线详情 (pages/route-detail)
- 地图预览（带轨迹）
- 路线信息（距离/爬升/难度/时长）
- GPX 轨迹高亮显示
- 调起微信导航

### 附近路线 (pages/nearby)
- 列表模式展示路线
- 支持搜索、筛选、排序
- 下拉刷新
- 点击进入详情

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/routes/nearby` | GET | 搜索附近路线 |
| `/api/routes/{id}` | GET | 获取路线详情 |
| `/api/routes/{id}/gpx` | GET | 下载 GPX 轨迹 |

## 发布

1. 在微信开发者工具中点击「上传」
2. 登录微信公众平台，在「版本管理」中提交审核
3. 审核通过后即可发布

## 注意事项

- 地图标记图标需要放在 `images/` 目录
- 小程序需要用户授权位置信息
- 确保已配置合法域名
- iOS 和 Android 有不同的地图实现，注意测试
