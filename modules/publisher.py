"""
模块 ⑥：自动发布 — social-auto-upload
将成品视频自动发布到抖音/快手/B站/小红书等平台
"""

import os
import sys
import subprocess
from pathlib import Path
from typing import Optional


class VideoPublisher:
    """
    多平台自动发布引擎
    基于 dreammis/social-auto-upload (9.5k stars)
    """

    def __init__(self, auto_upload_dir: Optional[str] = None):
        self.auto_upload_dir = auto_upload_dir
        self._available = None

    @property
    def available(self) -> bool:
        """检查 social-auto-upload 是否可用"""
        if self._available is None:
            try:
                result = subprocess.run(
                    ["social-auto-upload", "--help"],
                    capture_output=True, text=True
                )
                self._available = result.returncode == 0
            except FileNotFoundError:
                self._available = False

            if self._available:
                print("[Publisher] social-auto-upload 可用")
            else:
                print("[Publisher] social-auto-upload 未安装")
                print("[Publisher] 安装: pip install social-auto-upload")
        return self._available

    def publish(
        self,
        video_path: str,
        platform: str,
        title: str,
        tags: Optional[list] = None,
        description: Optional[str] = None,
        cookie_file: Optional[str] = None
    ) -> dict:
        """
        发布视频到指定平台

        Args:
            video_path: 视频路径
            platform: 目标平台 — douyin/kuaishou/xiaohongshu/bilibili/weishi
            title: 视频标题
            tags: 话题标签列表
            description: 视频描述
            cookie_file: Cookie 文件路径

        Returns:
            {"success": True/False, "message": "...", "url": "..."}
        """
        if not self.available:
            return {
                "success": False,
                "platform": platform,
                "message": "social-auto-upload 未安装"
            }

        tags = tags or []
        tags_str = ",".join(tags)

        # 获取对应平台的 Cookie
        if cookie_file is None:
            cookie_file = f"./cookies/{platform}.txt"
        cookie_path = Path(cookie_file)

        if not cookie_path.exists():
            return {
                "success": False,
                "platform": platform,
                "message": f"Cookie 文件不存在: {cookie_file}，请先在浏览器登录平台后导出"
            }

        print(f"[Publisher] 发布到 {platform}: {title}")

        cmd = [
            "social-auto-upload",
            "--platform", platform,
            "--video", video_path,
            "--title", title,
            "--cookie", str(cookie_path)
        ]

        if tags:
            cmd.extend(["--tags", tags_str])
        if description:
            cmd.extend(["--description", description])

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 分钟超时
            )
            success = result.returncode == 0
            return {
                "success": success,
                "platform": platform,
                "message": result.stdout[:500] if success else result.stderr[:500]
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "platform": platform,
                "message": "发布超时（5分钟）"
            }
        except Exception as e:
            return {
                "success": False,
                "platform": platform,
                "message": str(e)
            }

    def publish_multi(
        self,
        video_path: str,
        platforms: dict,
        title: str,
        tags: Optional[list] = None,
        description: Optional[str] = None
    ) -> list:
        """
        同时发布到多个平台

        Args:
            video_path: 视频路径
            platforms: 平台配置 {"douyin": {"enabled": True, "cookie_file": "..."}, ...}
            title: 视频标题
            tags: 话题标签
            description: 描述

        Returns:
            [{"platform": "douyin", "success": True, ...}, ...]
        """
        results = []
        for platform_name, config in platforms.items():
            if not config.get("enabled", False):
                continue

            print(f"\n[Publisher] ===== 发布到 {platform_name} =====")
            result = self.publish(
                video_path=video_path,
                platform=platform_name,
                title=title,
                tags=tags,
                description=description,
                cookie_file=config.get("cookie_file")
            )
            results.append(result)

            status = "✓ 成功" if result["success"] else f"✗ 失败: {result['message'][:100]}"
            print(f"[Publisher] {platform_name}: {status}")

        return results


def run_publish(
    video_path: str,
    platform: str = "douyin",
    title: str = "",
    tags: Optional[list] = None,
    cookie_file: Optional[str] = None
) -> dict:
    """快捷函数"""
    publisher = VideoPublisher()
    return publisher.publish(
        video_path=video_path,
        platform=platform,
        title=title,
        tags=tags,
        cookie_file=cookie_file
    )
