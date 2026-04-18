# HotBalloon OSM 路线爬取系统

从 OpenStreetMap Overpass API 爬取骑行/徒步路线数据。

## 目录结构

```
spider/
├── __init__.py          # 包初始化
├── osm_spider.py        # Overpass API 爬虫
├── gpx_downloader.py    # GPX 文件下载器
├── runner.py            # 主入口
├── data/
│   └── gpx/             # GPX 文件存放目录
└── README.md
```

## 安装依赖

```bash
pip install requests gpxpy
```

## 使用方法

### 快速演示（爬取北京区域 5 条路线）

```bash
cd /root/.openclaw/workspace/projects/traveshare/backend
python -m spider.runner
```

### 指定区域和数量

```bash
# 爬取上海区域（121.2, 31.0, 31.4, 121.8）10 条骑行路线
python -m spider.runner --bbox 31.0 121.2 31.4 121.8 --limit 10 --types bicycle
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--bbox S W N E` | 区域边界（南、西、北、东） | 北京区域 |
| `--limit N` | 爬取路线数量 | 5 |
| `--types T [T...]` | 路线类型 | bicycle hiking |
| `--output DIR` | GPX 保存目录 | data/gpx |

## API 说明

### OSMSpider

```python
from spider.osm_spider import OSMSpider

spider = OSMSpider()

# 获取路线列表
routes = spider.fetch_routes(
    bbox={"south": 39.0, "west": 115.0, "north": 41.0, "east": 118.0},
    route_types=["bicycle", "hiking"],
    limit=100,
)

# 提取路线成员
members = spider.get_route_members(routes)
```

### GPXDownloader

```python
from spider.gpx_downloader import GPXDownloader

downloader = GPXDownloader(output_dir="data/gpx")

# 单个下载
ok, path, err = downloader.download_gpx(gpx_id=123)

# 批量下载
result = downloader.download_batch([123, 456, 789])
```

## Overpass 查询示例

骑行路线查询：
```
[out:json][timeout:25];
relation["route"="bicycle"]["name"]~"."(39.0,115.0,41.0,118.0);
out body;
>;
out skel qt;
```

徒步路线查询：
```
[out:json][timeout:25];
relation["route"="hiking"]["name"]~"."(39.0,115.0,41.0,118.0);
out body;
>;
out skel qt;
```

## 注意事项

- Overpass API 为公共免费服务，请勿高频请求（建议间隔 > 5 秒）
- 部分路线没有公开 GPX 文件，只会下载元数据
- 路线元数据保存在 `data/routes_meta.json`
