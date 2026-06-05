#!/bin/bash
# ============================================
#  视频一键通 — macOS .app 构建脚本
# ============================================
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
DIST_DIR="$PROJECT_DIR/dist"
PYTHON="/Users/gechi/.workbuddy/binaries/python/envs/shipin/bin/python"

echo ""
echo "  🔨 视频一键通 — macOS App 构建"
echo "  ================================="
echo "  项目目录: $PROJECT_DIR"
echo "  输出目录: $DIST_DIR"
echo ""

# 1. 确保依赖已安装
echo "[1/4] 检查依赖..."
$PYTHON -c "import pywebview, gradio, PyInstaller" 2>/dev/null || {
    echo "  ⚠️  缺少依赖，正在安装..."
    $PYTHON -m pip install pyinstaller pywebview -q
}
echo "  ✅ 依赖就绪"

# 2. 清理旧构建
echo "[2/4] 清理旧构建..."
rm -rf "$PROJECT_DIR/build" "$PROJECT_DIR/dist"
echo "  ✅ 清理完成"

# 3. 生成图标（如果不存在）
ICON_PATH="$PROJECT_DIR/assets/icon.icns"
if [ ! -f "$ICON_PATH" ]; then
    echo "  ⚠️  未找到图标文件 assets/icon.icns，将使用默认图标"
    echo "     提示：将 .icns 文件放到 assets/icon.icns 即可自定义图标"
fi

# 4. PyInstaller 构建
echo "[3/4] PyInstaller 构建中..."
cd "$PROJECT_DIR"
$PYTHON -m PyInstaller \
    --noconfirm \
    --clean \
    --windowed \
    --name "视频一键通" \
    --add-data "config.yaml:." \
    --add-data "prompts:prompts" \
    --add-data "assets:assets" \
    --hidden-import gradio \
    --hidden-import gradio.blocks \
    --hidden-import gradio.components \
    --hidden-import gradio.themes \
    --hidden-import modules \
    --hidden-import modules.extractor \
    --hidden-import modules.rewriter \
    --hidden-import modules.voice_cloner \
    --hidden-import modules.digital_human \
    --hidden-import modules.composer \
    --hidden-import modules.publisher \
    --hidden-import modules.auth_helper \
    --hidden-import whisper \
    --hidden-import torch \
    --hidden-import PIL \
    --hidden-import numpy \
    --hidden-import yaml \
    --hidden-import requests \
    --hidden-import click \
    --hidden-import openai \
    --hidden-import srt \
    --hidden-import ffmpeg_python \
    --hidden-import webview \
    --hidden-import webview.platforms.cocoa \
    --hidden-import Foundation \
    --hidden-import AppKit \
    --hidden-import WebKit \
    --hidden-import pydantic \
    --hidden-import fastapi \
    --hidden-import uvicorn \
    --hidden-import aiofiles \
    --hidden-import anyio \
    --hidden-import starlette \
    --hidden-import markdown_it \
    --hidden-import huggingface_hub \
    --exclude-module tkinter \
    --exclude-module matplotlib \
    --exclude-module scipy \
    --exclude-module pandas \
    --exclude-module IPython \
    --exclude-module jupyter \
    --exclude-module PyQt5 \
    --exclude-module PySide2 \
    --exclude-module Pyside6 \
    --osx-bundle-identifier "com.shipin.yijiantong" \
    desktop_app.py \
    2>&1 | tail -20

echo ""

# 5. 检查输出
if [ -d "$DIST_DIR/视频一键通.app" ]; then
    APP_SIZE=$(du -sh "$DIST_DIR/视频一键通.app" | cut -f1)
    echo "[4/4] ✅ 构建成功！"
    echo ""
    echo "  📦 App: $DIST_DIR/视频一键通.app"
    echo "  📏 大小: $APP_SIZE"
    echo ""
    echo "  双击打开即可使用，或拖入 Applications 文件夹安装"
else
    # 可能输出名不一样
    FOUND=$(find "$DIST_DIR" -name "*.app" -maxdepth 2 2>/dev/null | head -1)
    if [ -n "$FOUND" ]; then
        echo "[4/4] ✅ 构建成功！"
        echo "  📦 App: $FOUND"
    else
        echo "[4/4] ❌ 构建失败，检查上方错误信息"
        echo "  提示: 可重试或手动运行:"
        echo "  $PYTHON -m PyInstaller shipinyijiantong.spec"
        exit 1
    fi
fi
