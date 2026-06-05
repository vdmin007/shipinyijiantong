# 🎬 视频一键通

> AI 数字人口播视频自动化生成系统 | 全本地运行 | macOS + Windows

对标视频 → 提取文案 → AI仿写 → 声音克隆 → 数字人口播 → 字幕+BGM+标题+封面 → 多平台自动发布

---

## 快速开始

```bash
# 1. 一键安装依赖
bash scripts/install_deps.sh

# 2. 启动 Web UI（黑橙暗色主题）
bash run.sh

# 或指定端口/亮色主题
bash run.sh --port 7891 --light

# 3. 浏览器打开
# http://localhost:7890
```

## 命令行方式

```bash
python3 main.py -i 对标视频.mp4 -a 主播照片.png -v 参考音频.wav
```

## 项目结构

```
shipinyijiantong/
├── app.py                  # Web UI（Gradio）
├── main.py                 # CLI 主入口
├── config.yaml             # 全局配置
├── requirements.txt        # Python 依赖
├── run.sh                  # 快速启动脚本
├── modules/                # 6 大核心模块
│   ├── extractor.py        # ① 文案提取（Whisper）
│   ├── rewriter.py         # ② 文案仿写（LLM）
│   ├── voice_cloner.py     # ③ 声音克隆（CosyVoice）
│   ├── digital_human.py    # ④ 数字人渲染（SadTalker）
│   ├── composer.py         # ⑤ 视频合成（FFmpeg）
│   └── publisher.py        # ⑥ 自动发布（social-auto-upload）
├── models/                 # 外部模型仓库
├── assets/                 # 素材资源
├── prompts/                # Prompt 模板
├── scripts/                # 安装脚本
├── output/                 # 产物输出
└── cookies/                # 平台 Cookie
```

## 开源组件

| 组件 | 用途 | Stars |
|------|------|-------|
| OpenAI Whisper | 语音识别 | 75k+ |
| CosyVoice（阿里） | 声音克隆 | 22k+ |
| SadTalker | 数字人口播 | 12k+ |
| FFmpeg | 视频处理 | 行业标准 |
| social-auto-upload | 多平台发布 | 9.5k+ |

## 主题

默认黑橙暗色主题，点击按钮一键切换亮色。macOS + Windows 双平台支持。
