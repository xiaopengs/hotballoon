# HotBalloon 系统端到端测试报告

> 测试时间：2026-04-18 18:53 GMT+8
> 测试环境：Ubuntu + Python FastAPI + PostgreSQL/PostGIS + OpenResty
> 项目路径：/root/.openclaw/workspace/projects/traveshare/

---

## 一、后端 API 测试

### 1.1 健康检查
```
GET /api/health
```
| 项目 | 结果 |
|------|------|
| HTTP 状态码 | ✅ 200 |
| 响应体 | `{"code":0,"data":{"status":"ok","routes_count":3}}` |
| 结论 | **通过** |

### 1.2 附近路线搜索
```
GET /api/routes/nearby?lat=39.9&lng=116.4&radius=30000
```
| 项目 | 结果 |
|------|------|
| HTTP 状态码 | ✅ 200 |
| 返回路线数 | 3 条 |
| 数据字段完整性 | ✅ id, name, type, difficulty, distance_km, elevation_gain_m, duration_min, dist_km, tags |
| 结论 | **通过** |

### 1.3 路线类型统计
```
GET /api/routes/types
```
| 项目 | 结果 |
|------|------|
| HTTP 状态码 | ✅ 200 |
| 响应体 | `{"hiking":1,"cycling":2}` |
| 结论 | **通过** |

### 1.4 路线详情查询
```
GET /api/routes/{id}  (id=1,2,3)
```
| 路线 | 结果 |
|------|------|
| ID=1 西山森林公园环线 | ✅ 200，`source=crawl`，字段完整 |
| ID=2 奥森慢跑路线 | ✅ 200 |
| ID=3 颐和园至香山骑行 | ✅ 200 |
| 结论 | **通过** |

### 1.5 GPX 数据获取
```
GET /api/routes/{id}/gpx
```
| 路线 | 结果 |
|------|------|
| ID=1 | ❌ 404 — `{"detail":"Route or GPX not found"}` |
| ID=2 | ❌ 404 — 同上 |
| ID=3 | ❌ 404 — 同上 |
| 原因 | 数据库中所有路线的 `gpx_data` 和 `gpx_path` 字段均为 NULL（爬虫导入时未保存 GPX 内容） |
| 结论 | **失败** — GPX 数据缺失 |

---

## 二、前端页面检查

### 2.1 端口 8000 根路径（后端直接服务前端）
```
GET http://localhost:8000/
```
| 项目 | 结果 |
|------|------|
| 页面标题 | 🎈 热气球 - 户外路线发现 |
| HTML 加载 | ✅ 正常 |
| 静态资源引用 | ✅ `/static/css/style.css`、`/static/js/api.js` 等路径正确 |
| 高德地图 API | ⚠️ 仍使用占位符 `YOUR_AMAP_KEY` |
| 结论 | **部分通过** — 页面可访问，但高德 Key 未替换 |

### 2.2 静态资源可用性
| 资源 | 路径 | 结果 |
|------|------|------|
| CSS | `/static/css/style.css` | ✅ 200 |
| JS api.js | `/static/js/api.js` | ✅ 200 |
| JS app.js | `/static/js/app.js` | ✅ 可访问 |
| JS location.js | `/static/js/location.js` | ✅ 可访问 |
| JS map.js | `/static/js/map.js` | ✅ 可访问 |
| 高德地图 CSS | `https://a.amap.com/jsapi_demos/static/demo-center/css/demo-center.min.css` | ⚠️ 需联网验证 |

### 2.3 端口 80 前端检查
```
GET http://localhost/index.html
```
| 项目 | 结果 |
|------|------|
| 页面内容 | ❌ 返回 Nginx 默认页面（"恭喜，站点创建成功！"），**不是 HotBalloon 前端** |
| 原因 | 端口 80 的 OpenResty 配置指向 `/www/sites/thinkspc.fun/`，不是 HotBalloon 前端目录 |
| 结论 | **失败** — 外部无法通过 80 端口访问 HotBalloon 前端 |

---

## 三、端到端流程验证

### 3.1 前端 → 后端 API 调用链
| 步骤 | 预期行为 | 实际结果 |
|------|----------|----------|
| 前端 JS 调用 `/api/routes/nearby` | 返回附近路线列表 | ✅ 后端正常响应 |
| 前端解析 JSON 并渲染路线列表 | 显示距离、难度、标签 | ✅ 数据结构完整 |
| 前端点击路线调用 `/api/routes/{id}` | 显示路线详情 | ✅ 正常响应 |
| 前端点击"下载GPX"调用 `/api/routes/{id}/gpx` | 返回 GPX XML 数据 | ❌ 返回 404 |

### 3.2 数据格式正确性
| 字段 | nearby 响应 | detail 响应 | 结论 |
|------|-------------|-------------|------|
| id | ✅ int | ✅ int | 通过 |
| name | ✅ string | ✅ string | 通过 |
| type | ✅ string | ✅ string | 通过 |
| difficulty | ✅ string | ✅ string | 通过 |
| distance_km | ✅ float | ✅ float | 通过 |
| elevation_gain_m | ✅ int | ✅ int | 通过 |
| duration_min | ✅ int | ✅ int | 通过 |
| dist_km（nearby 专有） | ✅ float | N/A | 通过 |
| tags | ✅ string | ✅ string | 通过 |
| source | N/A | ✅ string | 通过 |
| created_at | N/A | ✅ ISO8601 | 通过 |

---

## 四、系统瓶颈检查

### 4.1 内存使用
| 指标 | 值 |
|------|------|
| 总内存 | 3719 MB |
| 已使用 | 2370 MB（63.7%） |
| 空闲 | 211 MB |
| 可用（含 buff/cache） | 1011 MB |
| Swap | 0 MB（未配置） |
| 结论 | ⚠️ 内存压力中等，空闲仅 211MB，建议配置 Swap |

### 4.2 磁盘使用
| 指标 | 值 |
|------|------|
| 总容量 | 50 GB |
| 已使用 | 29 GB（58%） |
| 可用 | 19 GB |
| 结论 | ✅ 磁盘空间充足 |

### 4.3 数据库连接
| 指标 | 结果 |
|------|------|
| PostgreSQL 端口 | ✅ localhost:5432 — accepting connections |
| 数据库名 | ✅ traveshare |
| PostGIS 扩展 | ✅ 已安装 |
| 连接认证 | ✅ trust 模式（本地） |
| 结论 | **正常** |

### 4.4 日志检查
| 日志路径 | 结果 |
|----------|------|
| `/root/.openclaw/workspace/projects/traveshare/logs/backend.log` | ❌ 文件不存在（日志未写入文件） |
| uvicorn 进程 | ✅ 正在运行（PID 1168934） |
| Docker 容器日志 | ✅ openresty 容器运行正常 |
| 结论 | ⚠️ 日志未持久化，难以排查问题 |

### 4.5 容器资源
| 容器 | CPU | 内存使用 | 内存上限 |
|------|-----|----------|----------|
| 1Panel-halo-VUpK | 0.00% | 324.1 MB / 3.63 GB | 8.71% |
| 1Panel-mysql-Ye8v | 0.39% | 489.1 MB / 3.63 GB | 13.15% |
| 1Panel-openresty-w43L | 0.01% | 19.96 MB / 3.63 GB | 0.54% |

---

## 五、测试结果汇总

| 测试项 | 状态 | 说明 |
|--------|------|------|
| /api/health | ✅ 通过 | 正常 |
| /api/routes/nearby | ✅ 通过 | 返回 3 条路线，数据完整 |
| /api/routes/types | ✅ 通过 | 统计正确 |
| /api/routes/{id} | ✅ 通过 | 所有路线详情正常 |
| /api/routes/{id}/gpx | ❌ 失败 | 所有路线 GPX 数据为空 |
| 前端 index.html (8000) | ✅ 通过 | 页面正常加载 |
| 静态资源 CSS/JS | ✅ 通过 | 所有静态文件可访问 |
| 高德地图 API Key | ⚠️ 警告 | 仍为 `YOUR_AMAP_KEY` 占位符 |
| 端口 80 前端 | ❌ 失败 | OpenResty 指向其他站点 |
| 内存使用 | ⚠️ 警告 | 空闲仅 211MB，无 Swap |
| 数据库连接 | ✅ 通过 | PostgreSQL 正常 |
| 日志持久化 | ⚠️ 警告 | backend.log 不存在 |

**通过率：7/11（63.6%）**

---

## 六、问题分析与修复建议

### 问题 1：所有路线 GPX 数据为空（严重）
**原因：** 爬虫导入路线时，只导入了元数据（名称、距离、难度等），`gpx_data` 和 `gpx_path` 字段均为 NULL。`/api/routes/{id}/gpx` 端点正确返回 404。

**影响：** 用户无法下载任何路线的 GPX 文件，前端 GPX 功能完全不可用。

**修复建议：**
1. 重新从数据源（如两步路、六只脚）抓取 GPX 文件并关联到现有路线
2. 或补充 GPX 下载/生成逻辑
3. 建议在 `spider/` 目录添加 GPX 下载步骤

### 问题 2：高德地图 Key 为占位符（严重）
**位置：** `frontend/index.html` 第 ~95 行
```html
<script src="https://webapi.amap.com/maps?v=2.0&key=YOUR_AMAP_KEY&plugin=AMap.Geolocation"></script>
```

**影响：** 地图无法加载，所有基于地图的功能（定位、显示路线）不可用。

**修复建议：**
1. 向高德开放平台申请 JS API Key
2. 替换 `YOUR_AMAP_KEY` 为真实 Key
3. 若生产环境建议配置 `.env` 文件管理 Key

### 问题 3：端口 80 无法访问 HotBalloon 前端（中等）
**原因：** OpenResty（端口 80）的 site 配置指向 `/www/sites/thinkspc.fun/`，不是 HotBalloon 的 `frontend/` 目录。

**影响：** 用户无法通过常规 80 端口（HTTP）访问前端，需直接访问 8000 端口。

**修复建议（三选一）：**
1. **方案 A（推荐）：** 在 OpenResty 中为 HotBalloon 添加独立的 server 块，监听不同域名或路径
2. **方案 B：** 修改现有配置，将 `/` 路径反向代理到 `localhost:8000`
3. **方案 C：** 通过 1Panel 网站管理添加 HotBalloon 前端站点

### 问题 4：日志未持久化（中等）
**原因：** DEPLOY.md 提到 `nohup uvicorn ... > ../logs/backend.log 2>&1 &`，但实际进程可能以其他方式启动，导致日志未写入文件。

**影响：** 难以排查故障和监控错误。

**修复建议：**
1. 配置 uvicorn 日志输出到 `/root/.openclaw/workspace/projects/traveshare/logs/backend.log`
2. 或使用 `logging.conf` 配置 Python logging 模块
3. 确保 `logs/` 目录存在

### 问题 5：内存压力（低）
**现状：** 空闲内存仅 211MB，无 Swap。

**修复建议：**
1. 配置 Swap 分区（建议 1-2GB）
2. 监控各容器内存使用，防止 OOM
3. 当前 uvicorn 为单进程，可考虑 Gunicorn 多 worker（需更多内存）

---

## 七、总结

HotBalloon 后端核心 API 全部正常运行，数据结构完整，PostgreSQL/PostGIS 集成良好。前端通过端口 8000 可正常访问。但存在三个阻断性问题需要修复后才能投入使用：

1. **GPX 数据为空** — 所有路线没有可下载的轨迹文件
2. **高德 Key 未配置** — 地图完全不可用
3. **端口 80 未正确配置** — 外部访问不便

建议按 **问题 2 → 问题 1 → 问题 3** 的顺序修复。
