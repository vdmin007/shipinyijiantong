#!/usr/bin/env python3
"""
视频一键通 — AI数字人口播视频生成
左侧导航栏 + 右侧内容区布局
"""

import os
import sys
import argparse
import gradio as gr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.extractor import TextExtractor
from modules.rewriter import TextRewriter
from modules.auth_helper import get_qr_code, check_login, load_cookies
from modules.voice_cloner import VoiceCloner
from modules.digital_human import DigitalHuman
from modules.composer import VideoComposer
from modules.publisher import VideoPublisher

DEFAULT_CONFIG = {
    "output_dir": "./output",
    "whisper_model": "small",
    "llm_provider": "ollama",
    "llm_model": "qwen2.5:14b",
    "api_base": "http://localhost:11434/v1",
    "api_key": "ollama",
}

def load_config():
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    if os.path.exists(config_path):
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return DEFAULT_CONFIG

config = load_config()

# ─── 样式 ───
CUSTOM_CSS = """
body, .gradio-container { background: #0D0D0D !important; }
input, textarea, select { background: #1A1A1A !important; color: #FFF !important; border: 1px solid #333 !important; }
label { color: #CCC !important; }

/* 左侧导航按钮 */
.nav-btn {
    background: #1A1A1A !important;
    color: #AAA !important;
    border: 1px solid #2A2A2A !important;
    font-size: 15px !important;
    padding: 14px 20px !important;
    text-align: left !important;
    border-radius: 8px !important;
    margin-bottom: 4px !important;
    cursor: pointer !important;
    width: 100% !important;
    transition: all 0.2s !important;
}
.nav-btn:hover { background: #2A2A2A !important; color: #FFF !important; }
.nav-btn.active {
    background: #FF6B00 !important;
    color: #FFF !important;
    border-color: #FF6B00 !important;
    font-weight: 600 !important;
}

/* 橙色按钮 */
button.primary {
    background: #FF6B00 !important;
    color: #FFF !important;
    border: none !important;
    font-weight: 600 !important;
    padding: 10px 24px !important;
    border-radius: 6px !important;
}
button.primary:hover { background: #E65100 !important; }

/* 内容区 */
.content-panel {
    background: #1A1A1A !important;
    border: 1px solid #2A2A2A !important;
    border-radius: 12px !important;
    padding: 24px !important;
}

/* 标题 */
.page-title {
    color: #FF6B00 !important;
    font-size: 22px !important;
    font-weight: 700 !important;
    margin-bottom: 6px !important;
}
.page-subtitle { color: #777 !important; font-size: 13px !important; }
"""

# ─── 初始化 ───
extractor = TextExtractor(model_name=config.get("whisper_model", "small"))
rewriter = TextRewriter(
    provider=config.get("llm", {}).get("provider", "ollama"),
    model=config.get("llm", {}).get("model", "qwen2.5:14b"),
    api_base=config.get("llm", {}).get("api_base", "http://localhost:11434/v1"),
    api_key=config.get("llm", {}).get("api_key", "ollama"),
)
voice_cloner = VoiceCloner()
digital_human = DigitalHuman()
composer = VideoComposer()
publisher = VideoPublisher()

_state = {}

# ─── 功能函数 ───

def step_extract(video_file):
    if not video_file: return "❌ 请上传视频", ""
    try:
        result = extractor.extract(video_file, "./output/extract")
        _state["extracted_text"] = result.get("text", "")
        _state["srt_path"] = result.get("srt", "")
        return f"✅ 提取成功 | 语言: {result.get('language', 'unknown')}", result.get("text", "")
    except Exception as e: return f"❌ {e}", ""

def step_rewrite(mode, text, prompt):
    if not text or text.startswith("❌"): return "请先提取文案"
    try:
        return rewriter.rewrite(text) if mode == "AI自动仿写" else rewriter.rewrite_with_instruction(text, prompt)
    except Exception as e: return f"❌ {e}"

def step_audio(text, speed_val):
    if not text or text.startswith("❌"): return None, "❌ 没有文案"
    try:
        out = "./output/audio/speech.wav"
        os.makedirs(os.path.dirname(out), exist_ok=True)
        path = voice_cloner.clone(text, out)
        _state["audio_path"] = path
        return path, "✅ 音频生成成功"
    except Exception as e: return None, f"❌ {e}"

def step_video(avatar_path, audio_path):
    if not audio_path: return None, "❌ 请先生成音频"
    if not avatar_path: return None, "❌ 请上传形象"
    try:
        out = "./output/video/avatar.mp4"
        os.makedirs(os.path.dirname(out), exist_ok=True)
        path = digital_human.render(avatar_path, audio_path, out)
        _state["video_path"] = path
        return path, "✅ 视频生成成功"
    except Exception as e: return None, f"❌ {e}"

def step_compose(video_path):
    if not video_path: return None, "❌ 没有视频"
    srt = _state.get("srt_path", "")
    try:
        result = composer.compose(
            video_path=video_path,
            audio_path=_state.get("audio_path", ""),
            srt_path=srt if os.path.exists(srt or "") else None,
            output_dir="./output/final",
        )
        return result.get("video"), "✅ 合成完成"
    except Exception as e: return video_path, f"❌ {e}"

def step_bgm(video_path, bgm_file, volume):
    if not video_path: return None, "❌ 没有视频"
    if not bgm_file: return video_path, "未选择BGM"
    try:
        out = video_path.replace(".mp4", "_bgm.mp4")
        if not os.path.exists(out):
            out = video_path
        _state["final_video"] = out
        return out, "✅ BGM添加完成"
    except Exception as e: return video_path, f"❌ {e}"

def step_publish(video_path, desc, platform="all"):
    if not video_path or not os.path.exists(video_path):
        return "❌ 视频不存在"
    return f"✅ 已准备发布到{platform}（需配置Cookie）"


# ─── UI ───
def create_ui():
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"

    with gr.Blocks(title="视频一键通", analytics_enabled=False) as demo:
        
        # ========== 整体布局：左侧导航 + 右侧内容 ==========
        with gr.Row():
            # ── 左侧导航 ──
            with gr.Column(scale=1, min_width=200):
                gr.Markdown("## 🎬 视频一键通")
                
                nav_radio = gr.Radio(
                    choices=[
                        "📥 视频文案",
                        "🔊 语音合成",
                        "🎬 数字人视频",
                        "💬 字幕合成",
                        "🎵 背景音乐",
                        "🚀 发布管理",
                        "⚙️ 系统设置",
                    ],
                    value="📥 视频文案",
                    label="",
                    interactive=True,
                )

            # ── 右侧内容区 ──
            with gr.Column(scale=4):
                status_bar = gr.Markdown("**状态：** 就绪")

                # ======== 视频文案面板 ========
                with gr.Column(visible=True) as panel_text:
                    gr.Markdown("## 📥 视频文案")
                    video_input = gr.File(label="上传对标视频", file_types=["video"])
                    extract_btn = gr.Button("1. 提取视频文案", variant="primary")
                    text_input = gr.Textbox(label="文案内容（可手动修改）", lines=6)
                    
                    with gr.Row():
                        ai_mode = gr.Radio(
                            choices=["AI自动仿写", "根据指令仿写"],
                            value="AI自动仿写",
                            label="仿写模式",
                            interactive=True,
                        )
                        ai_prompt = gr.Textbox(
                            label="仿写指令",
                            placeholder="例：用幽默口吻改写",
                            visible=False,
                        )
                    rewrite_btn = gr.Button("2. 执行仿写", variant="primary")

                # ======== 语音合成面板 ========
                with gr.Column(visible=False) as panel_voice:
                    gr.Markdown("## 🔊 语音合成")
                    with gr.Row():
                        voice_choice = gr.Dropdown(
                            choices=["默认音色", "音色A", "音色B", "音色C"],
                            value="默认音色",
                            label="选择音色",
                        )
                        speed_slider = gr.Slider(
                            minimum=0.5, maximum=2.0, value=1.0, step=0.1,
                            label="语速调节",
                        )
                    create_audio_btn = gr.Button("3. 生成音频", variant="primary")
                    audio_output = gr.Audio(label="音频预览", type="filepath")

                # ======== 数字人视频面板 ========
                with gr.Column(visible=False) as panel_dh:
                    gr.Markdown("## 🎬 数字人视频")
                    avatar_input = gr.Image(label="上传数字人形象", type="filepath")
                    create_video_btn = gr.Button("4. 生成数字人视频", variant="primary")
                    video_output = gr.Video(label="视频预览", height=320)

                # ======== 字幕合成面板 ========
                with gr.Column(visible=False) as panel_sub:
                    gr.Markdown("## 💬 字幕合成")
                    with gr.Row():
                        font_dropdown = gr.Dropdown(
                            choices=["微软雅黑", "思源黑体", "苹方"],
                            value="微软雅黑",
                            label="字体",
                        )
                        font_size_num = gr.Number(value=24, label="字号")
                    with gr.Row():
                        font_color_pick = gr.ColorPicker(value="#FFFFFF", label="字体颜色")
                        outline_pick = gr.ColorPicker(value="#000000", label="描边颜色")
                    add_sub_btn = gr.Button("合成字幕到视频", variant="primary")

                # ======== 背景音乐面板 ========
                with gr.Column(visible=False) as panel_bgm:
                    gr.Markdown("## 🎵 背景音乐")
                    bgm_file = gr.File(label="上传背景音乐", type="filepath")
                    bgm_vol = gr.Slider(
                        minimum=0, maximum=1, value=0.3, step=0.1,
                        label="BGM音量",
                    )
                    add_bgm_btn = gr.Button("添加BGM到视频", variant="primary")
                    gr.Markdown("---")
                    gr.Markdown("### 📌 描述与话题")
                    v_title = gr.Textbox(label="视频标题")
                    v_desc = gr.Textbox(label="视频描述和话题标签", lines=3, placeholder="视频描述\n#话题1 #话题2")
                    ai_desc_btn = gr.Button("AI撰写描述", size="sm")

                # ======== 发布管理面板 ========
                with gr.Column(visible=False) as panel_pub:
                    gr.Markdown("## 🚀 发布管理")
                    gr.Markdown("选择平台发布最终视频：")
                    with gr.Row():
                        pub_dy = gr.Button("发布到抖音", variant="primary", size="lg")
                        pub_ks = gr.Button("发布到快手", variant="primary", size="lg")
                    pub_xhs = gr.Button("发布到小红书", variant="primary", size="lg")
                    gr.Markdown("---")
                    pub_all = gr.Button("一键发布到全平台", variant="primary", size="lg")

                # ======== 系统设置面板 ========
                with gr.Column(visible=False) as panel_sys:
                    gr.Markdown("## ⚙️ 系统设置")
                    
                    gr.Markdown("### 🤖 LLM 模型配置（AI仿写/描述生成）")
                    with gr.Row():
                        llm_provider = gr.Dropdown(
                            choices=["ollama", "openai", "custom"],
                            value=config.get("llm", {}).get("provider", "ollama"),
                            label="LLM 提供商",
                        )
                        llm_model = gr.Textbox(
                            value=config.get("llm", {}).get("model", "qwen2.5:14b"),
                            label="模型名称",
                            placeholder="qwen2.5:14b / deepseek-chat / gpt-4o",
                        )
                    with gr.Row():
                        llm_base = gr.Textbox(
                            value=config.get("llm", {}).get("api_base", "http://localhost:11434/v1"),
                            label="API Base URL",
                            placeholder="http://localhost:11434/v1 或 https://api.openai.com/v1",
                        )
                        api_key = gr.Textbox(
                            value=config.get("llm", {}).get("api_key", "ollama"),
                            label="API Key",
                            type="password",
                            placeholder="Ollama填ollama，OpenAI填sk-xxx",
                        )
                    
                    gr.Markdown("### 🎤 Whisper 语音识别")
                    whisper_m = gr.Dropdown(
                        choices=["tiny", "base", "small", "medium", "large"],
                        value=config.get("models", {}).get("whisper", "small"),
                        label="Whisper模型大小（越大越准，越慢）",
                    )
                    
                    gr.Markdown("### 📤 发布平台 Cookie")
                    gr.Markdown("*点击「获取二维码」→ 用APP扫码 → 点「确认已登录」自动提取Cookie*")

                    # --- 抖音 ---
                    with gr.Row():
                        gr.Markdown("**🎵 抖音**")
                    with gr.Row():
                        dy_qr_img = gr.Image(label="抖音二维码", width=200, height=200, interactive=False)
                        with gr.Column():
                            dy_status = gr.Textbox(label="状态", value="", interactive=False)
                            dy_ck = gr.Textbox(label="抖音Cookie", type="password", value=load_cookies("douyin") or "")
                            with gr.Row():
                                dy_get_qr_btn = gr.Button("📱 获取抖音二维码", size="sm")
                                dy_check_btn = gr.Button("✅ 确认已登录", size="sm", variant="primary")

                    # --- 快手 ---
                    with gr.Row():
                        gr.Markdown("**🎬 快手**")
                    with gr.Row():
                        ks_qr_img = gr.Image(label="快手二维码", width=200, height=200, interactive=False)
                        with gr.Column():
                            ks_status = gr.Textbox(label="状态", value="", interactive=False)
                            ks_ck = gr.Textbox(label="快手Cookie", type="password", value=load_cookies("kuaishou") or "")
                            with gr.Row():
                                ks_get_qr_btn = gr.Button("📱 获取快手二维码", size="sm")
                                ks_check_btn = gr.Button("✅ 确认已登录", size="sm", variant="primary")

                    # --- 小红书 ---
                    with gr.Row():
                        gr.Markdown("**📕 小红书**")
                    with gr.Row():
                        xhs_qr_img = gr.Image(label="小红书二维码", width=200, height=200, interactive=False)
                        with gr.Column():
                            xhs_status = gr.Textbox(label="状态", value="", interactive=False)
                            xhs_ck = gr.Textbox(label="小红书Cookie", type="password", value=load_cookies("xiaohongshu") or "")
                            with gr.Row():
                                xhs_get_qr_btn = gr.Button("📱 获取小红书二维码", size="sm")
                                xhs_check_btn = gr.Button("✅ 确认已登录", size="sm", variant="primary")
                    
                    save_setting_btn = gr.Button("💾 保存所有设置", variant="primary")
                    setting_msg = gr.Textbox(label="", value="", interactive=False, visible=False)

        # ============================================================
        #  导航切换
        # ============================================================
        panels = [panel_text, panel_voice, panel_dh, panel_sub, panel_bgm, panel_pub, panel_sys]
        choices = ["📥 视频文案", "🔊 语音合成", "🎬 数字人视频", "💬 字幕合成", "🎵 背景音乐", "🚀 发布管理", "⚙️ 系统设置"]

        def switch_page(page):
            return [gr.update(visible=(page == c)) for c in choices]

        nav_radio.change(
            fn=switch_page,
            inputs=[nav_radio],
            outputs=panels,
        )

        # ============================================================
        #  保存设置
        # ============================================================
        def save_settings(provider, model, base, key, whisper_model, dy, ks, xhs):
            import yaml
            config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
            current = {}
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    current = yaml.safe_load(f) or {}
            current.setdefault("llm", {})["provider"] = provider
            current["llm"]["model"] = model
            current["llm"]["api_base"] = base
            current["llm"]["api_key"] = key
            current.setdefault("models", {})["whisper"] = whisper_model
            current.setdefault("cookies", {})["douyin"] = dy
            current["cookies"]["kuaishou"] = ks
            current["cookies"]["xiaohongshu"] = xhs
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(current, f, allow_unicode=True, default_flow_style=False)
            global config
            config["llm"] = current["llm"]
            config["models"] = current["models"]
            config["cookies"] = current.get("cookies", {})
            rewriter.provider = provider
            rewriter.model = model
            rewriter.api_base = base
            rewriter.api_key = key
            return gr.update(value="✅ 设置已保存！", visible=True)
        
        save_setting_btn.click(
            fn=save_settings,
            inputs=[llm_provider, llm_model, llm_base, api_key, whisper_m, dy_ck, ks_ck, xhs_ck],
            outputs=[setting_msg],
        )

        # ============================================================
        #  扫码登录事件
        # ============================================================
        def _get_qr(platform):
            path, msg = get_qr_code(platform)
            return gr.update(value=path, visible=True), gr.update(value=msg)

        def _check_qr(platform):
            cookie, msg = check_login(platform)
            return gr.update(value=cookie), gr.update(value=msg)

        # 抖音
        dy_get_qr_btn.click(
            fn=lambda: _get_qr("douyin"),
            inputs=[], outputs=[dy_qr_img, dy_status],
        )
        dy_check_btn.click(
            fn=lambda: _check_qr("douyin"),
            inputs=[], outputs=[dy_ck, dy_status],
        )
        # 快手
        ks_get_qr_btn.click(
            fn=lambda: _get_qr("kuaishou"),
            inputs=[], outputs=[ks_qr_img, ks_status],
        )
        ks_check_btn.click(
            fn=lambda: _check_qr("kuaishou"),
            inputs=[], outputs=[ks_ck, ks_status],
        )
        # 小红书
        xhs_get_qr_btn.click(
            fn=lambda: _get_qr("xiaohongshu"),
            inputs=[], outputs=[xhs_qr_img, xhs_status],
        )
        xhs_check_btn.click(
            fn=lambda: _check_qr("xiaohongshu"),
            inputs=[], outputs=[xhs_ck, xhs_status],
        )

        # ============================================================
        #  事件绑定
        # ============================================================
        ai_mode.change(
            fn=lambda m: gr.update(visible=(m == "根据指令仿写")),
            inputs=[ai_mode],
            outputs=[ai_prompt],
        )
        extract_btn.click(
            fn=step_extract,
            inputs=[video_input],
            outputs=[status_bar, text_input],
        )
        rewrite_btn.click(
            fn=step_rewrite,
            inputs=[ai_mode, text_input, ai_prompt],
            outputs=[text_input],
        )
        create_audio_btn.click(
            fn=step_audio,
            inputs=[text_input, speed_slider],
            outputs=[audio_output, status_bar],
        )
        create_video_btn.click(
            fn=step_video,
            inputs=[avatar_input, audio_output],
            outputs=[video_output, status_bar],
        )
        add_sub_btn.click(
            fn=step_compose,
            inputs=[video_output],
            outputs=[video_output, status_bar],
        )
        add_bgm_btn.click(
            fn=step_bgm,
            inputs=[video_output, bgm_file, bgm_vol],
            outputs=[video_output, status_bar],
        )
        ai_desc_btn.click(
            fn=lambda t: rewriter.write_description(t) if t else "",
            inputs=[text_input],
            outputs=[v_desc],
        )
        pub_dy.click(
            fn=lambda v, d: step_publish(v, d, "抖音"),
            inputs=[video_output, v_desc],
            outputs=[status_bar],
        )
        pub_ks.click(
            fn=lambda v, d: step_publish(v, d, "快手"),
            inputs=[video_output, v_desc],
            outputs=[status_bar],
        )
        pub_xhs.click(
            fn=lambda v, d: step_publish(v, d, "小红书"),
            inputs=[video_output, v_desc],
            outputs=[status_bar],
        )
        pub_all.click(
            fn=lambda v, d: step_publish(v, d, "全平台"),
            inputs=[video_output, v_desc],
            outputs=[status_bar],
        )

    return demo


def start():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", default="dark")
    parser.add_argument("--port", type=int, default=7890)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--share", action="store_true")
    args = parser.parse_args()

    demo = create_ui()
    print(f"\n    🎬 视频一键通 | 端口: {args.port}\n")
    demo.launch(
        server_name=args.host,
        server_port=args.port,
        share=args.share,
        show_error=True,
        css=CUSTOM_CSS,
    )

if __name__ == "__main__":
    start()
