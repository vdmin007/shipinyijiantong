# -*- mode: python ; coding: utf-8 -*-
"""
视频一键通 — macOS PyInstaller 打包配置
"""
import os
import sys
from pathlib import Path

PROJECT_DIR = os.path.dirname(os.path.abspath(SPECPATH))

# ---- 收集数据文件 ----
added_files = []

# 项目配置文件
added_files.append((os.path.join(PROJECT_DIR, "config.yaml"), "."))

# Prompts
prompts_dir = os.path.join(PROJECT_DIR, "prompts")
if os.path.isdir(prompts_dir):
    added_files.append((prompts_dir, "prompts"))

# 空目录占位
for d in ["output", "output/final", "output/audio", "cookies", "assets", "assets/bgm"]:
    dp = os.path.join(PROJECT_DIR, d)
    if os.path.isdir(dp):
        added_files.append((dp, d))

# Gradio 模板 & 静态文件
import gradio
gradio_path = os.path.dirname(gradio.__file__)
templates_path = os.path.join(gradio_path, "templates")
if os.path.isdir(templates_path):
    added_files.append((templates_path, "gradio/templates"))

# Gradio _frontend (static assets)
frontend_path = os.path.join(gradio_path, "_frontend")
if os.path.exists(frontend_path):
    added_files.append((frontend_path, "gradio/_frontend"))

# ---- 隐藏导入 ----
hidden_imports = [
    # Gradio 相关
    "gradio", "gradio.blocks", "gradio.components", "gradio.themes",
    "gradio.processing_utils", "gradio.route_utils",
    "gradio.external", "gradio.events",
    "gradio.utils", "gradio.context",
    "gradio.layouts", "gradio.renderable",
    # 项目模块
    "modules", "modules.extractor", "modules.rewriter",
    "modules.voice_cloner", "modules.digital_human",
    "modules.composer", "modules.publisher", "modules.auth_helper",
    # 依赖
    "whisper", "torch", "torchaudio",
    "numpy", "PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont",
    "yaml", "requests", "click", "rich", "tqdm", "srt",
    "ffmpeg_python", "openai",
    "playwright", "playwright.sync_api",
    # pywebview
    "webview", "webview.platforms.cocoa",
    "webview.platforms", "webview.js", "webview.util",
    # PyObjC (pywebview 依赖)
    "Foundation", "AppKit", "WebKit", "Quartz",
    # 其他
    "json", "uuid", "tempfile", "threading",
    "subprocess", "re", "shutil", "urllib",
    "pydantic", "pydantic_core",
    "huggingface_hub", "tiktoken",
    "aiofiles", "fastapi", "starlette", "uvicorn",
    "markdown_it", "mdurl", "anyio",
]

# ---- macOS App Bundle 信息 ----
app_info = {
    "CFBundleName": "视频一键通",
    "CFBundleDisplayName": "视频一键通",
    "CFBundleIdentifier": "com.shipin.yijiantong",
    "CFBundleVersion": "0.1.0",
    "CFBundleShortVersionString": "0.1.0",
    "NSHighResolutionCapable": True,
    "LSMinimumSystemVersion": "12.0",
}

# ---- PyInstaller Analysis ----
a = Analysis(
    [os.path.join(PROJECT_DIR, "desktop_app.py")],
    pathex=[PROJECT_DIR],
    binaries=[],
    datas=added_files,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter", "matplotlib", "scipy", "pandas",
        "IPython", "jupyter", "notebook",
        "PyQt5", "PySide2", "PySide6",
        "wx", "traitlets", "debugpy",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="shipinyijiantong",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="shipinyijiantong",
)

app = BUNDLE(
    coll,
    name="视频一键通.app",
    icon=None,
    bundle_identifier=app_info["CFBundleIdentifier"],
    info_plist=app_info,
    version=app_info["CFBundleVersion"],
)
