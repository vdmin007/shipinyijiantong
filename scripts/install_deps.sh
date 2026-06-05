#!/bin/bash
# ============================================
# 视频一键通 — 环境一键安装脚本 (macOS)
# ============================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "╔══════════════════════════════════════════╗"
echo "║   视频一键通 — 环境安装脚本             ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
ORANGE='\033[0;33m'
NC='\033[0m'

# ============================================
# 1. 检查基础环境
# ============================================
echo -e "${ORANGE}[1/5] 检查基础环境...${NC}"

# Python
if command -v python3 &>/dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    echo -e "  Python: ${GREEN}$PYTHON_VERSION${NC}"
else
    echo -e "  ${RED}Python 3 未安装，请先安装${NC}"
    exit 1
fi

# FFmpeg
if command -v ffmpeg &>/dev/null; then
    echo -e "  FFmpeg: ${GREEN}$(ffmpeg -version 2>&1 | head -1 | awk '{print $3}')${NC}"
else
    echo -e "  ${YELLOW}安装 FFmpeg...${NC}"
    brew install ffmpeg
fi

# pip
if command -v pip3 &>/dev/null; then
    echo -e "  pip3: ${GREEN}可用${NC}"
else
    echo -e "  ${RED}pip3 未安装${NC}"
    exit 1
fi

# ============================================
# 2. 安装 Python 依赖
# ============================================
echo ""
echo -e "${ORANGE}[2/5] 安装 Python 依赖...${NC}"
cd "$PROJECT_DIR"
pip3 install -r requirements.txt
echo -e "  ${GREEN}✓ Python 依赖安装完成${NC}"

# ============================================
# 3. 下载 Whisper 模型
# ============================================
echo ""
echo -e "${ORANGE}[3/5] 预下载 Whisper 模型 (medium)...${NC}"
python3 -c "
import whisper
print('  下载 Whisper medium 模型...')
whisper.load_model('medium')
print('  ✓ Whisper 模型下载完成')
"

# ============================================
# 4. 安装 CosyVoice（可选，声音克隆）
# ============================================
echo ""
echo -e "${ORANGE}[4/5] 安装 CosyVoice（可选）...${NC}"
COSY_DIR="$PROJECT_DIR/models/CosyVoice"
if [ -d "$COSY_DIR" ]; then
    echo -e "  ${GREEN}CosyVoice 已存在，跳过${NC}"
else
    echo "  克隆 CosyVoice..."
    git clone https://github.com/FunAudioLLM/CosyVoice.git "$COSY_DIR"
    echo "  安装 CosyVoice 依赖..."
    cd "$COSY_DIR"
    pip3 install -r requirements.txt
    cd "$PROJECT_DIR"
    echo -e "  ${GREEN}✓ CosyVoice 安装完成${NC}"
    echo -e "  ${YELLOW}⚠️  请手动下载预训练模型到 $COSY_DIR/pretrained_models/${NC}"
fi

# ============================================
# 5. 安装 SadTalker（可选，数字人）
# ============================================
echo ""
echo -e "${ORANGE}[5/5] 安装 SadTalker（可选）...${NC}"
SAD_DIR="$PROJECT_DIR/models/SadTalker"
if [ -d "$SAD_DIR" ]; then
    echo -e "  ${GREEN}SadTalker 已存在，跳过${NC}"
else
    echo "  克隆 SadTalker..."
    git clone https://github.com/OpenTalker/SadTalker.git "$SAD_DIR"
    echo "  安装 SadTalker 依赖..."
    cd "$SAD_DIR"
    pip3 install -r requirements.txt
    cd "$PROJECT_DIR"
    echo -e "  ${GREEN}✓ SadTalker 安装完成${NC}"
    echo -e "  ${YELLOW}⚠️  请运行: cd $SAD_DIR && bash scripts/download_models.sh${NC}"
fi

# ============================================
# 完成
# ============================================
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   安装完成！                              ║"
echo "║                                          ║"
echo "║   启动 Web UI:                           ║"
echo "║   python3 app.py --theme dark           ║"
echo "║                                          ║"
echo "║   启动 CLI:                              ║"
echo "║   python3 main.py -i 视频.mp4 -a 照片.png║"
echo "╚══════════════════════════════════════════╝"
