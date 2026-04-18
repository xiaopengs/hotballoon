"""
GPX Downloader
从 OSM API 下载公开 GPX 文件
"""

import logging
import os
import time
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

# OSM GPX API 端点
OSM_GPX_API_URL = "https://www.openstreetmap.org/api/0.6/map"


class GPXDownloader:
    """GPX 文件下载器"""

    def __init__(self, output_dir: str = "data/gpx", timeout: int = 30):
        self.output_dir = Path(output_dir)
        self.timeout = timeout
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def download_gpx(self, gpx_id: int, retry: int = 3, retry_delay: float = 3.0) -> tuple:
        """
        通过 OSM API 下载 GPX 轨迹

        Args:
            gpx_id: OSM GPX 轨迹 ID
            retry: 重试次数
            retry_delay: 重试间隔（秒）

        Returns:
            (success: bool, filepath: str or None, error: str or None)
        """
        # OSM GPX 文件下载 URL
        url = f"https://www.openstreetmap.org/api/0.6/gpx/{gpx_id}/data"

        for attempt in range(1, retry + 1):
            try:
                logger.info(f"下载 GPX #{gpx_id} (尝试 {attempt}/{retry})")
                response = requests.get(
                    url,
                    timeout=self.timeout,
                    headers={"User-Agent": "HotBalloon-TraveShare/1.0"},
                )
                response.raise_for_status()

                # 保存文件
                filepath = self.output_dir / f"{gpx_id}.gpx"
                filepath.write_bytes(response.content)

                logger.info(f"✅ GPX #{gpx_id} 已保存至 {filepath}")
                return True, str(filepath), None

            except requests.RequestException as e:
                logger.warning(f"GPX #{gpx_id} 下载失败: {e}")
                if attempt < retry:
                    time.sleep(retry_delay)
                else:
                    logger.error(f"GPX #{gpx_id} 达到最大重试次数")
                    return False, None, str(e)

        return False, None, "unknown error"

    def download_batch(self, gpx_ids: list) -> dict:
        """
        批量下载 GPX 文件

        Args:
            gpx_ids: GPX ID 列表

        Returns:
            {"success": [filepaths], "failed": [(gpx_id, error)]}
        """
        success_list = []
        failed_list = []

        for gpx_id in gpx_ids:
            ok, filepath, err = self.download_gpx(gpx_id)
            if ok:
                success_list.append(filepath)
            else:
                failed_list.append((gpx_id, err))

            # 避免请求过快
            time.sleep(1)

        logger.info(
            f"批量下载完成: 成功 {len(success_list)}, 失败 {len(failed_list)}"
        )
        return {
            "success": success_list,
            "failed": failed_list,
        }
