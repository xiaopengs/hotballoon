#!/usr/bin/env python3
"""
OSM Spider Runner
爬取 OSM 骑行/徒步路线数据的主入口
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# 添加项目根目录到 path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from spider.osm_spider import OSMSpider, DEFAULT_BBOX
from spider.gpx_downloader import GPXDownloader

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("runner")


# 默认爬取区域配置（北京）
DEFAULT_REGION = {
    "name": "beijing",
    "bbox": {
        "south": 39.0,
        "west": 115.0,
        "north": 41.0,
        "east": 118.0,
    },
}


def parse_args():
    parser = argparse.ArgumentParser(description="OSM 路线爬取工具")
    parser.add_argument(
        "--bbox",
        nargs=4,
        type=float,
        metavar=("S", "W", "N", "E"),
        help="区域边界: south west north east",
    )
    parser.add_argument(
        "--limit", type=int, default=5, help="爬取路线数量，默认 5"
    )
    parser.add_argument(
        "--output", default="data/gpx", help="GPX 保存目录"
    )
    parser.add_argument(
        "--types",
        nargs="+",
        default=["bicycle", "hiking"],
        choices=["bicycle", "hiking"],
        help="路线类型",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # 确定区域
    if args.bbox:
        bbox = {
            "south": args.bbox[0],
            "west": args.bbox[1],
            "north": args.bbox[2],
            "east": args.bbox[3],
        }
        region_name = f"{args.bbox}"
    else:
        bbox = DEFAULT_REGION["bbox"]
        region_name = DEFAULT_REGION["name"]

    logger.info(f"🌍 爬取区域: {region_name}, bbox={bbox}")
    logger.info(f"📦 路线类型: {args.types}, 限制: {args.limit}")

    # 1. 初始化爬虫
    spider = OSMSpider()

    # 2. 爬取路线
    logger.info("🔍 开始从 Overpass API 爬取路线...")
    routes = spider.fetch_routes(
        bbox=bbox,
        route_types=args.types,
        limit=args.limit,
    )

    if not routes:
        logger.warning("未获取到任何路线数据，退出")
        return

    # 3. 展示路线信息
    logger.info(f"\n{'='*60}")
    logger.info(f"获取到 {len(routes)} 条路线:")
    for i, route in enumerate(routes[: args.limit], 1):
        tags = route.get("tags", {})
        name = tags.get("name", "未命名")
        route_type = tags.get("route", "unknown")
        osm_id = route.get("id")
        logger.info(
            f"  [{i}] OSM #{osm_id} | {route_type} | {name}"
        )
    logger.info(f"{'='*60}\n")

    # 4. 提取 GPX 可用的路线（tagged with gpx file）
    # OSM 上有公开 GPX 的路线会被标记为 associatedFile
    # 这里演示：直接下载 tag 中包含 gpx_id 的路线
    gpx_ids = []
    for route in routes:
        tags = route.get("tags", {})
        # 部分路线通过 relation 关联了 GPX 文件
        gpx_id = tags.get("gpx_id") or tags.get("file_id")
        if gpx_id:
            try:
                gpx_ids.append(int(gpx_id))
            except (ValueError, TypeError):
                pass

    # 5. 初始化下载器
    downloader = GPXDownloader(output_dir=args.output)

    if gpx_ids:
        logger.info(f"📥 开始下载 {len(gpx_ids)} 个 GPX 文件...")
        result = downloader.download_batch(gpx_ids)
        logger.info(
            f"✅ 成功 {len(result['success'])}, ❌ 失败 {len(result['failed'])}"
        )
    else:
        logger.info("ℹ️  未找到关联的 GPX 文件（部分路线可能没有公开 GPX）")
        logger.info("💡 提示: Overpass 查询已成功获取路线元数据，可进一步通过路线 geometry 构建 GPX")

    # 6. 保存路线元数据
    meta_path = Path(args.output).parent / "routes_meta.json"
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    import json
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(
            [
                {
                    "osm_id": r.get("id"),
                    "name": r.get("tags", {}).get("name"),
                    "type": r.get("tags", {}).get("route"),
                    "members_count": len(r.get("members", [])),
                }
                for r in routes
            ],
            f,
            ensure_ascii=False,
            indent=2,
        )
    logger.info(f"📄 路线元数据已保存: {meta_path}")

    logger.info("\n🎉 爬取完成!")


if __name__ == "__main__":
    main()
