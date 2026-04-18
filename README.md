# HotBalloon 热气球

> 轻量级户外路线共享平台，骑行/徒步爱好者的周边路线发现工具

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 产品介绍

HotBalloon 是一款帮助骑行和徒步爱好者**发现周边路线、分享轨迹**的工具。

- 无需下载 App，微信小程序直接使用
- 基于 GPS 定位，发现附近骑行/徒步路线
- 支持 GPX 轨迹导入和轨迹高亮展示
- 数据来源于 OpenStreetMap 公开数据 + 用户贡献

---

## 技术架构

```
┌─────────────────────────────────────────────────────┐
│                   微信小程序 (原生)                    │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │
│  │  地图页  │  │ 路线详情 │  │   附近路线列表    │ │
│  └──────────┘  └──────────┘  └──────────────────┘ │
│         Vant Weapp  UI 组件库                       │
└─────────────────────────────────────────────────────┘
                         │
                         ▼ HTTPS
┌─────────────────────────────────────────────────────┐
│              Nginx (反向代理 + SSL)                  │
│              域名: https://thinkspc.fun              │
└─────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────┐
│              FastAPI 后端 (Python)                    │
│  ┌──────────────┐  ┌────────────────────────────┐ │
│  │  REST API    │  │  爬虫系统 (OSM Overpass)   │ │
│  └──────────────┘  └────────────────────────────┘ │
│         PostgreSQL + PostGIS (地理空间数据)          │
└─────────────────────────────────────────────────────┘
```

---

## 项目结构

```
hotballoon/
├── miniprogram/               # 微信小程序（原生开发）
│   └── src/
│       ├── app.js/json/wxss  # 应用入口
│       ├── pages/             # 页面
│       │   ├── index/        # 地图首页
│       │   ├── route-detail/  # 路线详情
│       │   └── nearby/        # 附近路线列表
│       ├── components/        # 组件
│       │   ├── route-card/    # 路线卡片
│       │   └── location-button/
│       ├── utils/             # 工具模块
│       │   ├── api.js         # API 封装
│       │   ├── location.js    # 定位模块
│       │   └── gpx.js         # GPX 解析
│       └── styles/            # 全局样式变量
│
├── backend/                   # FastAPI 后端
│   ├── api/                   # API 路由
│   │   ├── routes.py          # 路线相关接口
│   │   ├── upload.py          # GPX 上传
│   │   └── auth.py            # 认证（Mock）
│   ├── models/                # 数据模型
│   │   └── route.py           # Route SQLAlchemy 模型
│   ├── schemas/               # Pydantic 模型
│   ├── services/              # 业务逻辑
│   │   ├── gpx_parser.py      # GPX 解析
│   │   └── route_service.py   # 路线服务
│   ├── spider/                # 爬虫模块
│   │   ├── osm_spider.py     # OSM Overpass 爬虫
│   │   ├── gpx_downloader.py # GPX 下载器
│   │   └── runner.py          # 爬取执行入口
│   ├── scripts/               # 数据脚本
│   │   ├── seed_beijing.py   # 北京路线种子数据
│   │   └── seed_shenzhen.py  # 深圳路线种子数据
│   ├── database/              # 数据库连接
│   ├── config.py              # 配置
│   ├── main.py                # FastAPI 入口
│   └── requirements.txt       # 依赖
│
├── data/                      # 数据目录
│   └── gpx/                   # GPX 文件存储
│
├── SPEC.md                    # 项目规格文档
├── DEPLOY.md                  # 部署文档
├── UI_GUIDE.md               # UI 设计规范
└── README.md
```

---

## 核心功能

### 小程序端

| 功能 | 说明 |
|------|------|
| GPS 定位 | 自动获取用户位置 |
| 附近路线搜索 | 基于 PostGIS ST_DWithin 半径搜索 |
| 地图展示 | 腾讯地图，路线标记 + 轨迹绘制 |
| 路线详情 | 距离/爬升/难度/时长，GPX 轨迹高亮 |
| 类型筛选 | 骑行 / 徒步切换 |
| 关键词搜索 | 按路线名搜索 |
| 轨迹导入 | 支持 GPX 文件上传 |

### 后端 API

| 接口 | 说明 |
|------|------|
| `GET /api/health` | 健康检查 |
| `GET /api/routes/nearby` | 附近路线搜索 |
| `GET /api/routes/search` | 关键词搜索 |
| `GET /api/routes/{id}` | 路线详情 |
| `GET /api/routes/{id}/gpx` | GPX 轨迹下载 |
| `POST /api/routes/upload` | GPX 文件上传 |
| `POST /api/auth/login` | 微信登录（Mock） |

---

## 技术栈

### 小程序
| 层级 | 技术 |
|------|------|
| 框架 | 微信小程序原生（WXML/WXSS/JS） |
| UI 组件 | Vant Weapp |
| 地图 | 腾讯位置服务 / 腾讯地图 SDK |
| 状态管理 | globalData + 事件总线 |

### 后端
| 层级 | 技术 |
|------|------|
| 框架 | FastAPI (Python 3.10+) |
| 数据库 | PostgreSQL 14 + PostGIS 3.2 |
| ORM | SQLAlchemy + GeoAlchemy2 |
| GPX 解析 | gpxpy |
| 爬虫 | requests + Overpass API |

### 部署
| 层级 | 技术 |
|------|------|
| Web 服务器 | Nginx (OpenResty) |
| HTTPS | Let's Encrypt SSL |
| 数据库 | Docker 容器（PostgreSQL） |

---

## 数据库设计

### routes 表

```sql
CREATE TABLE routes (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    type            VARCHAR(50),        -- cycling / hiking
    difficulty      VARCHAR(50),        -- 简单 / 中等 / 困难
    distance_km     DECIMAL(10, 2),   -- 总距离（公里）
    elevation_gain_m INTEGER,           -- 总爬升（米）
    duration_min    INTEGER,           -- 预计时长（分钟）
    location        GEOGRAPHY(POINT, 4326),  -- 起点坐标
    bounds          GEOGRAPHY(POLYGON, 4326), -- 轨迹外包矩形
    gpx_path        VARCHAR(500),      -- GPX 文件路径
    gpx_data        TEXT,              -- GPX 原始数据
    source          VARCHAR(100),      -- crawl / user
    tags            VARCHAR(255),      -- 标签
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_routes_location ON routes USING GIST (location);
CREATE INDEX idx_routes_bounds ON routes USING GIST (bounds);
```

### 附近搜索算法

使用 PostGIS 的 `ST_DWithin` 函数，基于地理空间索引，O(log n) 复杂度：

```sql
SELECT id, name, ST_Distance(location, ST_Point($lng, $lat)) / 1000 as dist_km
FROM routes
WHERE ST_DWithin(location, ST_Point($lng, $lat), $radius_m)
ORDER BY dist_km ASC
LIMIT 20;
```

---

## 数据来源

1. **OSM Overpass API** — 公开的 OpenStreetMap 骑行/徒步路线数据
2. **用户上传** — 支持 GPX 文件导入
3. **种子数据** — 北京/深圳南山地区 100+ 条预置路线

---

## 部署

### 环境要求

- Python 3.10+
- PostgreSQL 14+ with PostGIS
- Nginx
- 微信小程序 AppID

### 后端启动

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 小程序开发

1. 下载 [微信开发者工具](https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html)
2. 导入 `miniprogram/src/` 目录
3. 配置 `project.config.json` 中的 AppID
4. 在微信公众平台添加服务器域名：`https://thinkspc.fun`
5. 申请腾讯地图 Key，填入 `utils/location.js`
6. 执行「工具」→「构建 npm」安装 Vant Weapp
7. 导入成功后在开发者工具中预览

### 域名配置

已在 `https://thinkspc.fun` 部署 HTTPS：
- 小程序请求 → `https://thinkspc.fun/api/` → Nginx 反向代理 → 后端 `http://127.0.0.1:8000`

---

## 设计规范

详见 [UI_GUIDE.md](miniprogram/UI_GUIDE.md)

---

## License

MIT License
