"""
扫码登录模块 — 通过 Playwright 自动获取平台二维码，用户扫码后提取 Cookie
支持：抖音、快手、小红书
"""
import os
import time
import json
import threading
from typing import Dict, Optional, Tuple

from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page

# 全局存储活跃的登录会话
_active_sessions: Dict[str, dict] = {}

PLATFORM_CONFIG = {
    "douyin": {
        "name": "抖音",
        "url": "https://creator.douyin.com/",
        "home_patterns": ["/home", "/content", "/data"],
        "qr_selectors": [
            ".qrcode-img",
            "img[src*='qrcode']",
            "img[src*='qr_code']",
            ".qr-code img",
            ".qrcode-box img",
            "canvas.qrcode",
        ],
    },
    "kuaishou": {
        "name": "快手",
        "url": "https://cp.kuaishou.com/",
        "home_patterns": ["/profile", "/home", "/article"],
        "qr_selectors": [
            ".qrcode-img",
            "img[src*='qrcode']",
            "img[src*='qr_code']",
            ".login-qr img",
            ".qrcode img",
        ],
    },
    "xiaohongshu": {
        "name": "小红书",
        "url": "https://creator.xiaohongshu.com/",
        "home_patterns": ["/home", "/publish", "/data"],
        "qr_selectors": [
            ".qrcode-img",
            "img[src*='qrcode']",
            "img[src*='qr_code']",
            ".scan-code img",
            ".login-qrcode img",
        ],
    },
}


def _cleanup_session(platform: str):
    """清理登录会话"""
    if platform in _active_sessions:
        session = _active_sessions[platform]
        try:
            session.get("browser", None) and session["browser"].close()
        except Exception:
            pass
        del _active_sessions[platform]


def get_qr_code(platform: str, output_dir: str = "/tmp") -> Tuple[str, str]:
    """
    获取指定平台的登录二维码

    Args:
        platform: douyin / kuaishou / xiaohongshu
        output_dir: 二维码截图保存目录

    Returns:
        (qr_path, status_msg): 二维码图片路径 和 状态消息
    """
    _cleanup_session(platform)

    cfg = PLATFORM_CONFIG.get(platform)
    if not cfg:
        return "", f"❌ 不支持的平台: {platform}"

    os.makedirs(output_dir, exist_ok=True)
    qr_path = os.path.join(output_dir, f"qr_{platform}.png")

    try:
        pw = sync_playwright().start()
        # 优先使用系统 Chrome（无需下载），回退到 Playwright 自带 Chromium
        try:
            browser = pw.chromium.launch(
                channel="chrome",
                headless=True,
                args=["--no-sandbox", "--disable-setuid-sandbox"]
            )
        except Exception:
            browser = pw.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-setuid-sandbox"]
            )
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/130.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        # 导航到登录页
        page.goto(cfg["url"], wait_until="networkidle", timeout=30000)
        time.sleep(3)

        # 尝试点击"扫码登录"标签（有些平台默认显示密码登录）
        scan_tabs = [
            "text=扫码登录",
            "text=扫码",
            "text=二维码登录",
            "text=二维码",
            "[class*='qrcode']",
            "[class*='scan']",
        ]
        for selector in scan_tabs:
            try:
                el = page.locator(selector).first
                if el.is_visible(timeout=1000):
                    el.click()
                    time.sleep(1)
                    break
            except Exception:
                continue

        # 等待 QR 码出现
        qr_found = False
        for attempt in range(10):
            for selector in cfg["qr_selectors"]:
                try:
                    el = page.locator(selector).first
                    if el.is_visible(timeout=2000):
                        # 截图 QR 区域
                        box = el.bounding_box()
                        if box and box["width"] > 50 and box["height"] > 50:
                            el.screenshot(path=qr_path)
                            qr_found = True
                            break
                except Exception:
                    continue
            if qr_found:
                break
            time.sleep(1)

        # 如果找不到 QR 元素，截整个页面
        if not qr_found:
            page.screenshot(path=qr_path, full_page=True)

        # 保存会话
        _active_sessions[platform] = {
            "playwright": pw,
            "browser": browser,
            "context": context,
            "page": page,
            "config": cfg,
            "qr_path": qr_path,
        }

        return qr_path, f"📱 请用{cfg['name']}APP扫描左侧二维码"

    except Exception as e:
        _cleanup_session(platform)
        return "", f"❌ 获取二维码失败: {str(e)[:100]}"


def check_login(platform: str) -> Tuple[str, str]:
    """
    检查是否已扫码登录，成功则提取 Cookie

    Args:
        platform: douyin / kuaishou / xiaohongshu

    Returns:
        (cookie_str, status_msg): Cookie 字符串 和 状态消息
    """
    session = _active_sessions.get(platform)
    if not session:
        return "", '⚠️ 请先点击「获取二维码」'

    cfg = session["config"]
    page: Page = session["page"]
    context: BrowserContext = session["context"]
    browser: Browser = session["browser"]

    try:
        current_url = page.url
        # 检查是否已登录（URL 不再包含 login 字样）
        is_logged_in = False
        for pattern in cfg["home_patterns"]:
            if pattern in current_url and "login" not in current_url.lower():
                is_logged_in = True
                break

        # 也检查页面元素
        if not is_logged_in:
            try:
                # 检查是否有用户头像/昵称等登录成功标志
                logged_in_selectors = [
                    ".avatar",
                    ".user-avatar",
                    ".user-info",
                    ".header-avatar",
                    "[class*='user'] img",
                ]
                for sel in logged_in_selectors:
                    try:
                        if page.locator(sel).first.is_visible(timeout=1000):
                            is_logged_in = True
                            break
                    except Exception:
                        continue
            except Exception:
                pass

        if not is_logged_in:
            return "", "⏳ 尚未检测到登录，请用APP扫码后稍等几秒再试"

        # 已登录，提取 Cookie
        cookies = context.cookies()
        if not cookies:
            return "", "⚠️ 登录成功但未获取到Cookie"

        cookie_pairs = [f"{c['name']}={c['value']}" for c in cookies]
        cookie_str = "; ".join(cookie_pairs)

        # 保存到文件
        cookie_file = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "cookies",
            f"{platform}.json",
        )
        os.makedirs(os.path.dirname(cookie_file), exist_ok=True)
        with open(cookie_file, "w", encoding="utf-8") as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)

        # 清理会话
        try:
            browser.close()
        except Exception:
            pass
        del _active_sessions[platform]

        return (
            cookie_str,
            f"✅ {cfg['name']}登录成功！Cookie已保存到 cookies/{platform}.json",
        )

    except Exception as e:
        _cleanup_session(platform)
        return "", f"❌ 登录检查失败: {str(e)[:100]}"


def load_cookies(platform: str) -> Optional[str]:
    """从文件加载已保存的 Cookie"""
    cookie_file = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "cookies",
        f"{platform}.json",
    )
    if os.path.exists(cookie_file):
        try:
            with open(cookie_file, "r", encoding="utf-8") as f:
                cookies = json.load(f)
            return "; ".join([f"{c['name']}={c['value']}" for c in cookies])
        except Exception:
            pass
    return None


def get_session_status(platform: str) -> str:
    """获取当前登录会话状态"""
    if platform in _active_sessions:
        cfg = PLATFORM_CONFIG.get(platform, {})
        return f"🔄 {cfg.get('name', platform)} 等待扫码中..."
    return ""
