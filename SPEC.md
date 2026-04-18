# HotBalloon 热气球 项目规格文档

> ⚠️ **重要更新（2026-04-18）：** Web H5 版本暂停，**全面转向微信小程序**。采集模块（spider）保留。

## 1. 项目概述

### 1.1 项目名称
- **中文名：** 热气球
- **英文名：** HotBalloon
- **项目代号：** hotballoon
- **项目仓库名：** traverseshar
- **产品形态：** 微信小程序（主）+ Web 管理后台（备）

### 1.2 一句话描述
一款轻量级户外路线共享平台，帮助骑行和徒步爱好者发现、分享周边路线。

### 1.3 核心痛点
1. 没有一个大家都能看到的共享路线平台
2. 现有App（如两步路）太重，不想下载
3. 希望在骑行/徒步时能直接查看周边有什么路线

### 1.4 目标用户
- 骑行爱好者
- 徒步爱好者
- 户外运动初学者

---

## 2. 功能模块

### 2.1 核心功能

| 功能 | 优先级 | 说明 |
|------|--------|------|
| 当前位置定位 | P0 | 获取用户GPS坐标 |
| 附近路线搜索 | P0 | 基于坐标的半径搜索 |
| 路线地图展示 | P0 | 高德地图叠加GPX轨迹 |
| GPX文件上传 | P1 | 用户导入自己的路线 |
| 路线爬取系统 | P1 | 从公开数据源抓取路线 |
| 路线详情页 | P1 | 距离、爬升、难度等元信息 |

### 2.2 功能详细说明

#### 2.2.1 附近路线搜索
- 基于用户当前位置，搜索指定半径内的路线
- 默认搜索半径：3km（可配置1km/3km/5km/10km）
- 按距离排序
- 返回路线基本信息：名称、距离、类型、难度

#### 2.2.2 路线地图展示
- 高德地图作为底图
- 路线轨迹叠加显示
- 支持缩放、拖拽
- 点击路线标记查看详情

#### 2.2.3 GPX文件上传
- 支持拖拽上传
- 支持文件选择器
- 自动解析GPX，提取轨迹点
- 上传后自动入库

#### 2.2.4 路线爬取系统
- 数据来源：公开的OSM/第三方路线平台
- 爬取后解析GPX，提取元信息
- 存储到数据库
- 定时增量更新

#### 2.2.5 路线录制（未来扩展）
- 用户在网页端实时录制轨迹
- 类似两步路的记录功能

---

## 3. 技术方案

### 3.1 技术栈

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| 前端 | H5 + 微信内嵌H5 | 移动端适配，无需下载 |
| 地图 | 高德地图 JS API | 国内数据全，成熟稳定 |
| 定位 | 高德定位SDK / 浏览器Geolocation |  |
| 后端 | Python FastAPI | 轻量、异步、性能好 |
| 数据库 | PostgreSQL + PostGIS | 地理位置索引神器 |
| 爬虫 | Python requests / scrapy |  |
| 存储 | 本地文件系统 | GPX原始文件存储 |
| API格式 | RESTful JSON |  |

### 3.2 数据库设计

```sql
-- 路线表
CREATE TABLE routes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,           -- 路线名称
    type VARCHAR(50),                    -- 骑行/徒步
    difficulty VARCHAR(50),              -- 难度：简单/中等/困难
    distance_km DECIMAL(10, 2),          -- 距离（公里）
    elevation_gain_m INTEGER,            -- 爬升（米）
    duration_min INTEGER,                -- 预计时长（分钟）
    location GEOGRAPHY(POINT, 4326),    -- 起点坐标（PostGIS）
    bounds GEOGRAPHY(POLYGON, 4326),    -- 轨迹外包矩形
    gpx_path VARCHAR(500),              -- GPX文件路径
    gpx_data TEXT,                      -- GPX原始数据（冗余存储，方便查询）
    source VARCHAR(100),                -- 数据来源：crawl/user
    tags VARCHAR(255),                  -- 标签：环线/往返/单程
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 创建空间索引
CREATE INDEX idx_routes_location ON routes USING GIST (location);
CREATE INDEX idx_routes_bounds ON routes USING GIST (bounds);

-- 用户表（未来扩展，暂时不用）
-- CREATE TABLE users (
--     id SERIAL PRIMARY KEY,
--     openid VARCHAR(100) UNIQUE,
--     nickname VARCHAR(100),
--     avatar VARCHAR(500),
--     created_at TIMESTAMP DEFAULT NOW()
-- );
```

### 3.3 附近搜索算法

使用PostGIS的`ST_DWithin`函数：

```sql
SELECT id, name, type, distance_km,
       ST_Distance(location, ST_Point($lng, $lat)) / 1000 as dist_km
FROM routes
WHERE ST_DWithin(location, ST_Point($lng, $lat), $radius_m)
ORDER BY dist_km ASC
LIMIT 20;
```

### 3.4 GPX解析

使用`gpxpy`库解析GPX文件，提取：
- 轨迹点（lat, lng, ele, time）
- 总距离
- 总爬升
- 轨迹外包矩形（用于空间查询）

---

## 4. API设计

### 4.1 接口列表

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| GET | `/api/routes/nearby` | 附近路线搜索 |
| GET | `/api/routes/{id}` | 路线详情 |
| GET | `/api/routes/{id}/gpx` | 获取GPX数据 |
| POST | `/api/routes/upload` | 上传GPX文件 |
| GET | `/api/routes/types` | 获取路线类型统计 |

### 4.2 接口详情

#### GET `/api/routes/nearby`
**Query Parameters:**
- `lat` (float, required): 纬度
- `lng` (float, required): 经度
- `radius` (int, optional): 半径(米)，默认3000
- `type` (string, optional): 路线类型（cycling/hiking）
- `limit` (int, optional): 返回数量，默认20

**Response:**
```json
{
  "code": 0,
  "data": {
    "total": 100,
    "routes": [
      {
        "id": 1,
        "name": "西山森林公园环线",
        "type": "cycling",
        "difficulty": "中等",
        "distance_km": 15.5,
        "elevation_gain_m": 320,
        "duration_min": 90,
        "dist_km": 1.2,
        "tags": ["环线", "公园"]
      }
    ]
  }
}
```

#### GET `/api/routes/{id}`
**Response:**
```json
{
  "code": 0,
  "data": {
    "id": 1,
    "name": "西山森林公园环线",
    "type": "cycling",
    "difficulty": "中等",
    "distance_km": 15.5,
    "elevation_gain_m": 320,
    "duration_min": 90,
    "start_point": {"lat": 39.9, "lng": 116.3},
    "tags": ["环线", "公园"],
    "source": "crawl",
    "created_at": "2026-04-18T10:00:00Z"
  }
}
```

#### POST `/api/routes/upload`
**Body:** multipart/form-data
- `file`: GPX文件
- `name`: 路线名称（可选，从GPX提取）
- `type`: 路线类型（可选）
- `tags`: 标签（可选）

**Response:**
```json
{
  "code": 0,
  "data": {
    "id": 100,
    "name": "我的新路线",
    "message": "上传成功"
  }
}
```

---

## 5. 项目结构

```
hotballoon/
├── backend/
│   ├── main.py                 # FastAPI入口
│   ├── config.py               # 配置文件
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py           # 路线相关API
│   │   └── upload.py           # 上传API
│   ├── models/
│   │   ├── __init__.py
│   │   └── route.py            # 数据模型
│   ├── services/
│   │   ├── __init__.py
│   │   ├── gpx_parser.py       # GPX解析服务
│   │   └── route_service.py    # 路线业务逻辑
│   ├── spider/
│   │   ├── __init__.py
│   │   └── osm_spider.py       # OSM数据爬取
│   └── database/
│       ├── __init__.py
│       └── db.py               # 数据库连接
├── frontend/
│   ├── index.html              # 入口页
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   ├── app.js              # 主逻辑
│   │   ├── map.js              # 地图模块
│   │   ├── location.js         # 定位模块
│   │   └── api.js              # API调用
│   └── assets/
│       └── icons/
├── data/
│   └── gpx/                    # GPX文件存储
├── requirements.txt
├── SPEC.md
└── README.md
```

---

## 6. 部署方案

### 6.1 环境要求
- Python 3.10+
- PostgreSQL 14+ with PostGIS extension
- 1GB+ RAM
- 公网IP或内网穿透

### 6.2 数据库初始化

```sql
-- 创建数据库
CREATE DATABASE traveshare;

-- 启用PostGIS
CREATE EXTENSION postgis;

-- 建表（参考 DEPLOY.md 完整SQL）
```

详细步骤见 `DEPLOY.md`。

### 6.3 启动后端

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 6.4 前端部署
- 前端纯静态，FastAPI 已内置静态文件服务
- 访问 `http://IP:8000/` 即可
- 高德地图 Key 需要在 `index.html` 中替换为真实 Key

### 6.5 部署状态
- [x] PostgreSQL 14 + PostGIS 已安装并运行
- [x] 数据库 `traveshare` 已创建，routes 表已建
- [x] 后端服务运行在 `0.0.0.0:8000`
- [x] 前端页面可访问
- [x] 健康检查通过
- [x] 附近路线搜索 API 验证通过
- [x] GPX 上传功能已实现
- [ ] 高德地图 Key 待配置
- [ ] OSM 爬虫待实现

---

## 7. 路线爬取策略（V1）

### 7.1 数据来源
1. **OSM Overpass API** — 免费、公开的地图数据
   - 查询自行车路线（route=bicycle）
   - 查询徒步路线（route=hiking）
2. **公开GPX数据源** — 如 Bikemap、Komoot 的公开分享

### 7.2 爬取逻辑
```
1. 定义区域范围（北京/上海/全国）
2. Overpass查询获取路线OSM数据
3. 下载对应GPX文件
4. 解析GPX，提取元信息
5. 存储到数据库
```

### 7.3 Overpass查询示例
```
[out:json][timeout:25];
(
  relation["route"="bicycle"]["name"]~".*";
  relation["route"="hiking"]["name"]~".*";
);
out body geom;
```

---

## 8. 待确认事项

- [ ] **中文名称** — 英文已定 TraveShare，中文待起
- [ ] **搜索半径默认值** — 3km是否合适？
- [ ] **初始数据区域** — 从哪个城市/区域开始？
- [ ] **难度评级标准** — 简单/中等/困难如何定义？

---

## 9. 未来扩展

- [ ] 用户系统（微信登录）
- [ ] 路线评论和收藏
- [ ] 路线录制功能
- [ ] 离线地图瓦片缓存
- [ ] 导航模式（跟随路线导航）
- [ ] 社区UGC激励

---

_文档版本：v0.1_  
_创建时间：2026-04-18_
