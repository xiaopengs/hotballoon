# HotBalloon Backend

Travel route sharing platform backend — FastAPI + PostgreSQL/PostGIS.

## 技术栈

- **Python 3.10+** / **FastAPI**
- **PostgreSQL 14+** with **PostGIS** extension
- **asyncpg** + **SQLAlchemy** (GeoAlchemy2) for async DB access
- **gpxpy** for GPX file parsing

## 项目结构

```
backend/
├── main.py              # FastAPI 入口
├── config.py            # 配置（环境变量）
├── requirements.txt     # 依赖
├── README.md            # 本文件
│
├── database/
│   └── db.py            # 异步数据库连接 (asyncpg)
│
├── models/
│   └── route.py         # SQLAlchemy Route 模型 (PostGIS 字段)
│
├── schemas/
│   └── route.py         # Pydantic 请求/响应模型
│
├── services/
│   ├── gpx_parser.py    # GPX 解析服务
│   └── route_service.py # 路线 CRUD + 空间查询
│
├── api/
│   └── routes.py        # API 路由定义
│
└── utils/
    └── response.py      # 统一响应格式
```

## 快速启动

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置数据库

确保 PostgreSQL 已安装并启用了 PostGIS：

```sql
-- 创建数据库
CREATE DATABASE traveshare;

\c traveshare

-- 启用 PostGIS
CREATE EXTENSION IF NOT EXISTS postgis;

-- 可选：创建用户
CREATE USER postgres WITH PASSWORD 'postgres';
GRANT ALL PRIVILEGES ON DATABASE traveshare TO postgres;
```

### 3. 环境变量（可选）

创建 `backend/.env`：

```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/traveshare
DATABASE_URL_SYNC=postgresql://postgres:postgres@localhost:5432/traveshare
DEBUG=True
UPLOAD_DIR=/tmp/traveshare/gpx
```

### 4. 启动服务

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

服务启动后：
- API 文档：http://localhost:8000/docs
- 健康检查：`GET /api/health`

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| GET | `/api/routes/nearby?lat=&lng=&radius=&type=&limit=` | 附近路线搜索 |
| GET | `/api/routes/{id}` | 获取路线详情 |
| GET | `/api/routes/{id}/gpx` | 下载路线 GPX 文件 |
| POST | `/api/routes/upload` | 上传 GPX 文件创建路线 |

### 附近路线搜索示例

```bash
curl "http://localhost:8000/api/routes/nearby?lat=39.9&lng=116.4&radius=10000&type=cycling&limit=10"
```

### 上传 GPX 示例

```bash
curl -X POST "http://localhost:8000/api/routes/upload" \
  -F "file=@your_route.gpx" \
  -F "name=北京骑行路线" \
  -F "route_type=cycling"
```

## 统一响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

- `code=0` 表示成功，非 0 表示错误
- `data` 字段承载实际数据

## 数据库表结构

```sql
CREATE TABLE routes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50),            -- cycling, hiking
    difficulty VARCHAR(50),
    distance_km DECIMAL(10, 2),
    elevation_gain_m INTEGER,
    duration_min INTEGER,
    location GEOGRAPHY(POINT, 4326),   -- 起点坐标
    bounds GEOGRAPHY(POLYGON, 4326),  -- 外包矩形
    gpx_path VARCHAR(500),
    gpx_data TEXT,
    source VARCHAR(100),         -- crawl, user
    tags VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_routes_location ON routes USING GIST (location);
CREATE INDEX idx_routes_bounds ON routes USING GIST (bounds);
```

## 开发说明

- 所有数据库操作均为异步（asyncpg + AsyncSession）
- 空间查询使用 PostGIS `ST_DWithin`（支持球面距离）
- GPX 解析自动计算：总距离、爬升、外包矩形
- 路线上传后 GPX 文件保存在 `UPLOAD_DIR` 目录
