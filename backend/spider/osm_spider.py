"""
OSM Overpass API Spider
从 OpenStreetMap Overpass API 爬取骑行/徒步路线数据
"""

import json
import logging
import time
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# Overpass API 端点
OVERPASS_API_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

# 默认查询区域（北京）
DEFAULT_BBOX = {
    "south": 39.0,
    "west": 115.0,
    "north": 41.0,
    "east": 118.0,
}


class OSMSpider:
    """OSM Overpass API 爬虫，支持多节点 failover"""

    def __init__(self, api_urls: list = None, timeout: int = 120):
        self.api_urls = api_urls or OVERPASS_API_URLS
        self.timeout = timeout
        self._current_url_idx = 0

    def build_query(
        self,
        bbox: dict,
        route_types: Optional[list] = None,
        limit: int = 100,
    ) -> str:
        """
        构建 Overpass QL 查询语句

        Args:
            bbox: 区域边界 {"south", "west", "north", "east"}
            route_types: 路线类型列表，默认 ["bicycle", "hiking"]
            limit: 最大返回数量

        Returns:
            Overpass QL 查询字符串
        """
        if route_types is None:
            route_types = ["bicycle", "hiking"]

        s, w, n, e = bbox["south"], bbox["west"], bbox["north"], bbox["east"]
        bbox_str = f"({s},{w},{n},{e});"

        route_queries = []
        for rt in route_types:
            route_queries.append(
                f'relation["route"="{rt}"]["name"]({s},{w},{n},{e});'
            )

        query = f"""[out:json][timeout:25][maxsize:1073741824];
(
  {" ".join(route_queries)}
);
out body {limit};
>;
out skel qt;
"""
        return query

    def _api_url(self) -> str:
        return self.api_urls[self._current_url_idx % len(self.api_urls)]

    def fetch(self, query: str, retry: int = 3, retry_delay: float = 10.0) -> dict:
        """
        向 Overpass API 发送查询请求，支持多节点 failover

        Args:
            query: Overpass QL 查询字符串
            retry: 每节点重试次数
            retry_delay: 重试间隔（秒）

        Returns:
            OSM JSON 响应数据
        """
        errors = []
        for url_idx in range(len(self.api_urls)):
            api_url = self._api_url()
            for attempt in range(1, retry + 1):
                try:
                    logger.info(f"Overpass API 请求 [{api_url}] (尝试 {attempt}/{retry})")
                    response = requests.post(
                        api_url,
                        data={"data": query},
                        timeout=self.timeout,
                        headers={"User-Agent": "HotBalloon-TraveShare/1.0"},
                    )
                    response.raise_for_status()
                    return response.json()
                except requests.RequestException as e:
                    logger.warning(f"请求失败 [{api_url}]: {e}")
                    errors.append((api_url, str(e)))
                    if attempt < retry:
                        logger.info(f"等待 {retry_delay}s 后重试...")
                        time.sleep(retry_delay)
                    else:
                        logger.warning(f"节点 {api_url} 不可用，切换节点...")
                        self._current_url_idx += 1

        logger.error(f"所有 {len(self.api_urls)} 个 API 节点均失败")
        raise RuntimeError(f"All Overpass API endpoints failed: {errors}")

    def fetch_routes(
        self,
        bbox: Optional[dict] = None,
        route_types: Optional[list] = None,
        limit: int = 100,
    ) -> list:
        """
        爬取指定区域内的路线数据

        Args:
            bbox: 区域边界，默认使用 DEFAULT_BBOX
            route_types: 路线类型列表
            limit: 最大返回数量

        Returns:
            路线元素列表（relation 节点）
        """
        if bbox is None:
            bbox = DEFAULT_BBOX

        query = self.build_query(bbox, route_types, limit)
        logger.info(f"查询区域 bbox={bbox}, types={route_types}, limit={limit}")

        data = self.fetch(query)

        # 提取 relation 元素
        elements = data.get("elements", [])
        routes = [el for el in elements if el.get("type") == "relation"]

        logger.info(f"共获取 {len(routes)} 条路线")
        return routes

    def get_route_members(self, routes: list) -> dict:
        """
        从路线元素中提取成员（way 节点）

        Args:
            routes: 路线元素列表

        Returns:
            {relation_id: [way_ids]} 映射
        """
        members_map = {}
        for route in routes:
            route_id = route.get("id")
            members = route.get("members", [])
            way_ids = [
                m["ref"]
                for m in members
                if m.get("type") == "way"
            ]
            members_map[route_id] = way_ids
        return members_map
