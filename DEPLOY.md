# HotBalloon 部署文档

## 环境要求

- Python 3.10+
- PostgreSQL 14+ with PostGIS extension
- 1GB+ RAM
- Ubuntu/Debian 系统

## 快速部署

### 1. 安装 PostgreSQL + PostGIS

```bash
# 安装
apt-get update
apt-get install -y postgresql postgresql-contrib postgis postgresql-14-postgis-3

# 启动
pg_ctlcluster 14 main start

# 验证
su - postgres -c "psql -c 'SELECT 1'"
```

### 2. 初始化数据库

```bash
su - postgres -c "psql -c \"CREATE DATABASE traveshare;\""
su - postgres -c "psql -d traveshare -c 'CREATE EXTENSION IF NOT EXISTS postgis;'"

# 设置密码
su - postgres -c "psql -d traveshare -c \"ALTER USER postgres WITH PASSWORD 'postgres';\""
```

### 3. 创建数据表

```bash
su - postgres -c "psql -d traveshare" << 'EOF'
CREATE TABLE IF NOT EXISTS routes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50),
    difficulty VARCHAR(50),
    distance_km DECIMAL(10, 2),
    elevation_gain_m INTEGER,
    duration_min INTEGER,
    location GEOGRAPHY(POINT, 4326),
    bounds GEOGRAPHY(POLYGON, 4326),
    gpx_path VARCHAR(500),
    gpx_data TEXT,
    source VARCHAR(100),
    tags VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_routes_location ON routes USING GIST (location);
CREATE INDEX IF NOT EXISTS idx_routes_bounds ON routes USING GIST (bounds);
EOF
```

### 4. 配置认证（本地连接）

```bash
# 修改 pg_hba.conf，将 peer 改为 trust
sed -i 's/local   all             postgres                                peer/local   all             postgres                                trust/' /etc/postgresql/14/main/pg_hba.conf
sed -i 's/local   all             all                                     peer/local   all             all                                     trust/' /etc/postgresql/14/main/pg_hba.conf
pg_ctlcluster 14 main reload
```

### 5. 安装 Python 依赖

```bash
cd backend
pip install -r requirements.txt
```

### 6. 配置

创建 `backend/.env`：

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/traveshare
DATABASE_URL_SYNC=postgresql://postgres:postgres@localhost:5432/traveshare
AMAP_KEY=你的高德地图KEY
HOST=0.0.0.0
PORT=8000
DEBUG=true
```

### 7. 创建数据目录

```bash
mkdir -p /root/.openclaw/workspace/projects/traveshare/data/gpx
mkdir -p /root/.openclaw/workspace/projects/traveshare/logs
```

### 8. 启动后端

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

后台运行：
```bash
nohup uvicorn main:app --host 0.0.0.0 --port 8000 > ../logs/backend.log 2>&1 &
```

### 9. 验证

```bash
# 健康检查
curl http://localhost:8000/api/health

# 附近路线搜索
curl "http://localhost:8000/api/routes/nearby?lat=39.9&lng=116.4&radius=20000"
```

### 10. 前端部署

前端已集成到 FastAPI 静态文件服务中，访问 `http://服务器IP:8000/` 即可。

> 注意：需要将 `frontend/index.html` 中的 `YOUR_AMAP_KEY` 替换为真实的高德地图 JS API Key。

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| GET | `/api/routes/nearby?lat=&lng=&radius=` | 附近路线搜索 |
| GET | `/api/routes/{id}` | 路线详情 |
| GET | `/api/routes/{id}/gpx` | 获取GPX数据 |
| POST | `/api/routes/upload` | 上传GPX文件 |
| GET | `/api/routes/types` | 路线类型统计 |

## 常见问题

### Q: 连接数据库失败

1. 检查 PostgreSQL 是否运行：`pg_ctlcluster 14 main status`
2. 检查数据库是否存在：`su - postgres -c "psql -c '\\l'"`
3. 检查端口：`netstat -tlnp | grep 5432`

### Q: ImportError: No module named 'asyncpg'

```bash
pip install asyncpg psycopg2-binary
```

### Q: PostGIS 函数不存在

确保在数据库中创建了 PostGIS 扩展：
```sql
CREATE EXTENSION postgis;
```

### Q: 前端无法访问

1. 检查 uvicorn 是否在 8000 端口运行
2. 检查防火墙：`ufw allow 8000`
3. 检查前端文件是否存在于 `frontend/` 目录

## 生产环境建议

- 使用 Nginx 反向代理到 uvicorn
- 使用 systemd 管理进程
- 配置 HTTPS
- 使用云数据库替代本地 PostgreSQL
