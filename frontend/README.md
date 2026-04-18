# HotBalloon 前端 H5 页面

> 热气球旅行路线分享平台 - 移动端 H5 前端

## 技术栈

- 纯 HTML5 + CSS3 + JavaScript（零框架）
- 高德地图 JS API v2.0
- 浏览器 Geolocation API

## 目录结构

```
frontend/
├── index.html          # 主页面
├── css/
│   └── style.css       # 样式表
├── js/
│   ├── api.js          # API 请求封装
│   ├── location.js     # 地理定位管理
│   ├── map.js          # 高德地图封装
│   └── app.js          # 主逻辑入口
├── assets/
│   └── icons/          # 图标资源（预留）
└── README.md           # 本文件
```

## 高德地图 Key 配置（必须）

### 第一步：注册高德开发者账号

1. 访问 [高德开放平台](https://lbs.amap.com/)
2. 注册账号并完成开发者认证（个人认证即可）

### 第二步：创建应用并获取 Key

1. 进入「控制台」→「应用管理」→「我的应用」
2. 点击「添加 Key」，填写以下信息：
   - **Key 名称**：任意，如 `HotBalloon-H5`
   - **服务平台**：选择 **Web端（JS API）**
   - **域名白名单**：本地开发可留空，生产环境填入实际域名

### 第三步：替换代码中的占位符

打开 `index.html`，找到如下注释：

```html
<!--
  高德地图 Key 配置说明：
  将下方的 YOUR_AMAP_KEY 替换为你的真实 Key
-->
<script src="https://webapi.amap.com/maps?v=2.0&key=YOUR_AMAP_KEY"></script>
```

将 `YOUR_AMAP_KEY` 替换为你在高德控制台获取的真实 Key。

### 第四步：如果需要地理编码服务

逆地理编码（坐标 → 地址）需要额外申请 **Web服务 Key**：
- 在「控制台」→「应用管理」中再创建一个 **Web服务** 类型的 Key
- 在 `js/api.js` 的 `baseURL` 中填入对应的服务地址

## 快速开始

### 本地开发预览

使用任意静态服务器即可运行：

```bash
# Python 3
cd frontend
python -m http.server 8080

# Node.js (npx)
npx serve .

# 或直接用 VS Code Live Server 插件
```

然后在浏览器访问：`http://localhost:8080`

> ⚠️ 注意：Geolocation API 在非 HTTPS 环境下可能被浏览器限制，建议使用 HTTPS 或在真机测试。

### 手机预览

1. 确保手机和电脑在同一局域网
2. 使用 ngrok 或 localtunnel 将本地服务暴露到公网
3. 用手机浏览器访问生成的 URL

## API 对接说明

### 配置后端地址

打开 `js/api.js`，修改 `baseURL`：

```javascript
baseURL: 'https://your-api-server.com/api/v1',
```

### 接口说明

| 接口 | 方法 | 参数 | 说明 |
|------|------|------|------|
| `/routes/nearby` | GET | lat, lng, radius | 获取附近路线 |
| `/routes/:id` | GET | - | 获取路线详情 |
| `/routes/upload` | POST | FormData (gpx) | 上传 GPX 文件 |

### 模拟数据

当 API 不可用时（后端未部署），`app.js` 中的 `getMockRoutes()` 会自动返回 3 条模拟路线，保证页面可正常展示。

## 功能列表

- [x] 移动端 H5 适配
- [x] 高德地图展示
- [x] 自动定位当前用户位置
- [x] 手动重新定位按钮
- [x] 附近路线搜索与列表展示
- [x] 点击路线卡片高亮显示轨迹
- [x] 底部面板折叠/展开
- [x] 加载状态与空状态处理
- [x] Toast 错误提示
- [x] GPX 文件上传接口预留
- [x] API 请求封装（支持 Mock 降级）

## UI 设计

- **主色调**：热气球橙 `#FF6B35`
- **风格**：简洁轻盈，全屏沉浸地图
- **布局**：顶部标题栏 + 全屏地图 + 底部可折叠面板
- **字体**：系统默认无衬线字体栈

## 浏览器兼容

- iOS Safari 12+
- Chrome Android 80+
- 微信内置浏览器（需开启定位权限）

## License

MIT
