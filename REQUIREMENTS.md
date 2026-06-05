# 视频一键通 — 框架需求文档

> AI 数字人口播视频自动化生成系统 | macOS 优先 | 全本地运行

---

## 一、项目定位

对标 KrLongAI（旗博士）的核心流水线，用成熟、活跃维护的开源组件重新组装，确保 **macOS 原生可跑**、**组件可替换**、**模块解耦**。

```
对标视频 → 提取文案 → AI仿写 → 声音克隆 → 数字人口播 → 
字幕+BGM+标题+封面 → 多平台自动发布
```

---

## 二、核心流水线（6 大模块）

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ ① 文案   │ → │ ② 文案   │ → │ ③ 声音   │ → │ ④ 数字人 │ → │ ⑤ 视频   │ → │ ⑥ 自动   │
│   提取    │   │   仿写    │   │   克隆    │   │   渲染    │   │   合成    │   │   发布    │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
  Whisper         LLM API       CosyVoice      MuseTalk/        FFmpeg        social-auto
                                /Fish-Speech    SadTalker                     -upload
```

---

## 三、组件选型

| 模块 | 选型 | 仓库 | Stars | macOS | 原因 |
|------|------|------|-------|-------|------|
| ① 语音识别 | **Whisper** (OpenAI) | github.com/openai/whisper | 75k+ | ✅ 原生 | 最成熟，多语言，本地跑 |
| ② 文案仿写 | **LLM API**（可选本地 Ollama） | — | — | ✅ | 用你现有的 Ollama 或 API |
| ③ 声音克隆 | **CosyVoice** (阿里) | github.com/FunAudioLLM/CosyVoice | 22k+ | ✅ 支持 | 效果 SOTA，有 Mac 教程 |
| ③ 备选 | **Fish-Speech** | github.com/fishaudio/fish-speech | 20k+ | ✅ | 备选，Mac 支持好 |
| ④ 数字人口播 | **MuseTalk** (腾讯) | github.com/TMElyralab/MuseTalk | 10k+ | ⚠️ GPU | 实时级，效果最好 |
| ④ 备选 | **SadTalker** | github.com/OpenTalker/SadTalker | 12k+ | ✅ CPU可跑 | 一张照片+语音即可 |
| ⑤ 视频合成 | **FFmpeg** | ffmpeg.org | — | ✅ | 行业标准 |
| ⑥ 自动发布 | **social-auto-upload** | github.com/dreammis/social-auto-upload | 9.5k+ | ✅ | 抖音/快手/小红书/B站 |

### 选型逻辑

- **Whisper**：无争议，所有同类项目都用它
- **CosyVoice**：阿里 FunAudioLLM 出品，22k stars，Mac 实测可跑（CSDN/博客园都有教程），声音克隆效果是目前开源最佳
- **MuseTalk vs SadTalker**：MuseTalk 效果好但需要 GPU（NVIDIA），你的 Mac mini 是 Apple Silicon，**MPS 加速需验证**；SadTalker 有 Mac 安装教程，CPU 也能跑，作为保底方案
- **social-auto-upload**：9.5k stars，支持抖音/快手/小红书/B站/视频号/TikTok/YouTube，通过模拟浏览器操作实现自动上传

---

## 四、技术栈

| 层 | 选型 |
|----|------|
| 语言 | Python 3.11+ |
| 包管理 | pip + venv / conda |
| 视频处理 | FFmpeg (brew install) |
| AI 推理 | PyTorch (MPS for Apple Silicon) |
| LLM | OpenAI API / Ollama 本地 |
| CLI 框架 | Click / Typer |
| 配置管理 | YAML |
| Web 界面（可选二期） | Gradio / Streamlit |

---

## 五、详细模块设计

### 模块 ①：文案提取（`extractor.py`）

**输入**：对标视频文件（mp4）
**输出**：口播文案文本（txt）

**流程**：
```
视频 → FFmpeg 提取音频(wav) → Whisper 转写 → 文本清洗 → 输出文案
```

**代码来源**：直接复用 Whisper 官方 example + FFmpeg 命令
- `whisper.transcribe()` 核心就 3 行代码
- FFmpeg 提取音频一行命令

**关键参数**：
- Whisper model: `medium`（平衡速度与精度）
- 语言：自动检测，默认中文
- 输出格式：纯文本 + 带时间戳的 SRT

---

### 模块 ②：文案仿写（`rewriter.py`）

**输入**：原始文案文本 + 仿写指令
**输出**：优化后的口播文案

**流程**：
```
原始文案 → Prompt模板 → LLM → 语义仿写+结构重组 → 输出新文案
```

**代码来源**：直接调 LLM API，核心是 Prompt 工程

**Prompt 模板设计**：
```
你是一个专业的短视频口播文案写手。请根据以下参考文案，
进行语义级仿写：保留核心信息点，重新组织结构，
使语言更口语化、更有感染力，适合口播。

要求：
1. 保留原文的核心卖点和数据
2. 语言风格口语化，适合真人出镜口播
3. 控制字数在原文 ±20% 范围内
4. 添加合适的停顿标记（// 表示停顿）

参考文案：
{original_text}
```

**LLM 选择**：
- 首选：你本地 Ollama（免费）
- 备选：OpenAI API / 国内大模型 API

---

### 模块 ③：声音克隆（`voice_cloner.py`）

**输入**：参考音频（10-30秒）+ 目标文案文本
**输出**：合成语音文件（wav）

**方案 A — CosyVoice（首选）**：
```
参考音频 → CosyVoice 提取音色 → 文本合成语音 → 输出 wav
```

**方案 B — Fish-Speech（备选）**：
```
参考音频 → Fish-Speech 零样本克隆 → 文本合成 → 输出 wav
```

**代码来源**：直接 clone 仓库，走官方 demo 脚本

**CosyVoice Mac 安装要点**（已有验证教程）：
```bash
git clone https://github.com/FunAudioLLM/CosyVoice.git
cd CosyVoice
pip install -r requirements.txt
# 下载预训练模型
python example.py  # 官方 zero-shot demo
```

---

### 模块 ④：数字人口播（`digital_human.py`）

**输入**：人物照片/视频 + 合成语音
**输出**：数字人口播视频（无声）

**方案 A — SadTalker（保底，CPU 可跑）**：
```
照片 + 音频 → SadTalker → 人物说话视频
```
- 有 macOS 安装教程（gitee.com/kejiing/SadTalker）
- 效果：嘴型同步，头部自然微动

**方案 B — MuseTalk（理想，需要 GPU）**：
```
视频 + 音频 → MuseTalk → 高精度口型同步视频
```
- 效果远好于 SadTalker
- 但需要 NVIDIA GPU，Apple Silicon 待验证

**代码来源**：直接 clone 官方仓库，按 README 跑 demo

**默认策略**：先用 SadTalker 保底跑通，后续再尝试 MuseTalk MPS 适配

---

### 模块 ⑤：视频合成（`composer.py`）

**输入**：数字人视频 + 语音 + 字幕 + BGM + 标题/封面
**输出**：最终成品视频（mp4）

**流程**：
```
数字人视频 ─┐
合成语音   ─┤
字幕 SRT   ─┼─ FFmpeg → 最终成品视频
BGM 音频   ─┤
标题文字   ─┤
封面图片   ─┘
```

**代码来源**：FFmpeg 命令封装为 Python 函数

**具体操作**（FFmpeg 命令序列）：
1. 合并视频 + 音频
2. 烧录字幕（subtitles filter）
3. 叠加 BGM（amix，音量降到 20%）
4. 添加标题文字（drawtext filter，前 3 秒）
5. 生成封面（截取第 1 帧）

```python
# 核心命令示例
cmd = f"""
ffmpeg -i {video} -i {audio} -i {bgm} \
  -filter_complex "
    [2:a]volume=0.2[bgm];
    [1:a][bgm]amix=inputs=2:duration=first[aout];
    [0:v]subtitles={srt}:force_style='FontSize=24,PrimaryColour=&H00FFFFFF'[vsub];
    [vsub]drawtext=text='{title}':fontsize=36:fontcolor=white:box=1:boxcolor=black@0.5:x=(w-text_w)/2:y=20:enable='between(t,0,3)'[vout]
  " -map "[vout]" -map "[aout]" -c:v libx264 -c:a aac {output}
"""
```

---

### 模块 ⑥：自动发布（`publisher.py`）

**输入**：成品视频 + 标题 + 话题标签 + 平台选择
**输出**：各平台发布结果

**代码来源**：social-auto-upload（9.5k stars）

**支持的平台**：
| 平台 | 方式 | 状态 |
|------|------|------|
| 抖音 | 网页版 Cookie 模拟 | ✅ |
| 快手 | 网页版 Cookie 模拟 | ✅ |
| 小红书 | 网页版 Cookie 模拟 | ✅ |
| B站 | 网页版 Cookie 模拟 | ✅ |
| 视频号 | 网页版 Cookie 模拟 | ✅ |

**使用方式**：
```bash
# CLI 命令
social-auto-upload --platform douyin --video output.mp4 --title "标题" --tags "标签1,标签2"

# 或 Python API
from social_auto_upload import upload_to_douyin
upload_to_douyin(video_path, title, tags, cookie_path)
```

**前置条件**：需在浏览器登录各平台后导出 Cookie 文件

---

## 六、项目文件结构

```
shipinyijiantong/
├── README.md                 # 使用说明
├── requirements.txt          # Python 依赖
├── config.yaml               # 全局配置（模型路径、API key、平台 cookie 等）
├── main.py                   # 主入口，串联全流程
│
├── modules/
│   ├── __init__.py
│   ├── extractor.py          # ① 文案提取（Whisper + FFmpeg）
│   ├── rewriter.py           # ② 文案仿写（LLM）
│   ├── voice_cloner.py       # ③ 声音克隆（CosyVoice / Fish-Speech）
│   ├── digital_human.py      # ④ 数字人渲染（SadTalker / MuseTalk）
│   ├── composer.py           # ⑤ 视频合成（FFmpeg）
│   └── publisher.py          # ⑥ 自动发布（social-auto-upload）
│
├── prompts/
│   └── rewrite_prompt.txt    # 文案仿写 Prompt 模板
│
├── assets/
│   ├── bgm/                  # 背景音乐库
│   ├── fonts/                # 字幕字体
│   ├── covers/               # 封面模板
│   └── avatars/              # 数字人照片/视频素材
│
├── output/                   # 输出目录
│   ├── audio/                # 提取的音频/合成语音
│   ├── subtitle/             # SRT 字幕文件
│   ├── draft/                # 中间产物（数字人视频等）
│   └── final/                # 最终成品视频
│
├── tests/                    # 测试脚本
│   ├── test_extractor.py
│   ├── test_rewriter.py
│   └── ...
│
└── scripts/
    ├── install_deps.sh       # 一键安装依赖
    ├── download_models.sh    # 下载预训练模型
    └── setup_env.sh          # 环境初始化
```

---

## 七、主流程（main.py 伪代码）

```python
def pipeline(input_video: str, reference_audio: str, avatar_image: str):
    """
    视频一键通 - 全自动流水线
    """
    # ① 文案提取
    text = extractor.extract(input_video)
    
    # ② 文案仿写
    rewritten = rewriter.rewrite(text)
    
    # ③ 声音克隆
    speech = voice_cloner.clone(reference_audio, rewritten)
    
    # ④ 数字人渲染
    avatar_video = digital_human.render(avatar_image, speech)
    
    # ⑤ 视频合成（字幕+BGM+标题+封面）
    final_video = composer.compose(
        video=avatar_video,
        audio=speech,
        text=rewritten,
        config=cfg
    )
    
    # ⑥ 自动发布
    publisher.publish(final_video, platforms=["douyin", "kuaishou"])
    
    return final_video
```

---

## 八、config.yaml 设计

```yaml
# 模型路径
models:
  whisper: "medium"                    # tiny/base/small/medium/large
  whisper_path: "./models/whisper"
  cosyvoice_path: "./models/CosyVoice"
  sadtalker_path: "./models/SadTalker"

# LLM 配置
llm:
  provider: "ollama"                   # ollama / openai / custom
  model: "qwen2.5:14b"
  api_base: "http://localhost:11434"
  # api_key: "sk-xxx"                  # 如果用 OpenAI

# 输出
output:
  dir: "./output"
  keep_intermediate: false             # 是否保留中间产物

# 视频合成
composer:
  bgm_volume: 0.2                      # BGM 音量比例
  subtitle_font_size: 24
  subtitle_color: "white"
  title_duration: 3                    # 标题显示秒数
  resolution: "1080x1920"              # 竖屏 9:16

# 发布平台
platforms:
  douyin:
    enabled: true
    cookie_file: "./cookies/douyin.txt"
  kuaishou:
    enabled: true
    cookie_file: "./cookies/kuaishou.txt"
  xiaohongshu:
    enabled: false
    cookie_file: "./cookies/xhs.txt"
```

---

## 九、依赖清单（requirements.txt）

```
# 核心
openai-whisper>=20240930
ffmpeg-python>=0.2.0
pyyaml>=6.0

# LLM
openai>=1.0.0           # OpenAI API 兼容客户端（Ollama 也用这个）

# 声音克隆（CosyVoice）
# CosyVoice 有独立 requirements，单独安装

# 数字人（SadTalker）
# SadTalker 有独立 requirements，单独安装

# 自动发布
# social-auto-upload 有独立 requirements，单独安装

# CLI
click>=8.0
rich>=13.0              # 漂亮的终端输出

# 工具
pillow>=10.0
numpy>=1.24
```

---

## 十、硬件需求

| 环境 | 最低 | 推荐 |
|------|------|------|
| 系统 | macOS 13+ | macOS 14+ |
| 内存 | 16GB | 32GB+ |
| 存储 | 20GB（模型+依赖） | 50GB |
| GPU | 无（CPU 可跑） | Apple Silicon MPS 加速 |

**你的 Mac mini（Apple Silicon）**：内存满足则完全可跑。核心瓶颈在数字人渲染（SadTalker CPU 模式较慢），可后续优化。

---

## 十一、分阶段实施计划

### Phase 1：最小可用（MVP）— 跑通全流程
- [ ] 模块 ①②：Whisper 提取 + LLM 仿写
- [ ] 模块 ③：CosyVoice 安装 + 跑通
- [ ] 模块 ④：SadTalker 安装 + 跑通
- [ ] 模块 ⑤：FFmpeg 基础合成（视频+音频+字幕）
- [ ] 模块 ⑥：social-auto-upload 安装 + 测试抖音发布
- [ ] main.py 串联全流程

### Phase 2：体验优化
- [ ] 模块 ⑤：添加 BGM、标题、封面
- [ ] 模块 ⑥：接入快手、小红书
- [ ] config.yaml 完善
- [ ] 错误处理与日志

### Phase 3：高级功能
- [ ] Web 界面（Gradio）
- [ ] 批量处理
- [ ] 模板系统（不同行业的字幕/BGM/封面模板）
- [ ] MuseTalk 替换 SadTalker（如 MPS 可行）

---

## 十二、风险与对策

| 风险 | 概率 | 对策 |
|------|------|------|
| CosyVoice Mac 安装失败 | 中 | 切 Fish-Speech，Mac 验证可跑 |
| SadTalker 渲染太慢 | 高 | 先用 480p 输出，后续优化 |
| social-auto-upload 平台反爬 | 中 | Cookie 定期更新，降低频率 |
| Apple Silicon MPS 兼容 | 中 | 主力用 CPU，MPS 作加分项 |
| 抖音发布需要企业认证 | 中 | 先用个人号测试，企业号后补 |

---

*文档版本：v1.0 | 2026-06-02*
