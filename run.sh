#!/bin/bash
# ============================================
# 视频一键通 — 快速启动脚本
# ============================================

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# 默认参数
THEME="dark"
PORT=7890
SHARE=""

# 解析参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --light)  THEME="light"; shift ;;
        --port)   PORT="$2"; shift 2 ;;
        --share)  SHARE="--share"; shift ;;
        --cli)    shift; python3 main.py "$@"; exit $? ;;
        *)        shift ;;
    esac
done

echo ""
echo "  🎬 视频一键通"
echo "  主题: $THEME | 端口: $PORT"
echo "  打开浏览器访问: http://localhost:$PORT"
echo ""

# 绕过系统代理（否则 Gradio 自检会被代理拦截） 
export no_proxy="localhost,127.0.0.1,0.0.0.0,$no_proxy"
export NO_PROXY="localhost,127.0.0.1,0.0.0.0,$NO_PROXY"

/Users/gechi/.workbuddy/binaries/python/envs/shipin/bin/python app.py --theme "$THEME" --port "$PORT" $SHARE
