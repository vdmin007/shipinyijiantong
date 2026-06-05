#!/usr/bin/env python3
"""
视频一键通 — 主流程入口
全自动数字人口播视频生成流水线

用法:
    python main.py --input 对标视频.mp4 --avatar 主播照片.png --voice 参考音频.wav

    python main.py --config config.yaml --input 对标视频.mp4
"""

import os
import sys
import time
import yaml
import shutil
import click
from pathlib import Path
from datetime import datetime
from typing import Optional

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.extractor import TextExtractor
from modules.rewriter import TextRewriter
from modules.voice_cloner import VoiceCloner
from modules.digital_human import DigitalHuman
from modules.composer import VideoComposer
from modules.publisher import VideoPublisher


class Pipeline:
    """视频一键通 — 全自动流水线"""

    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.cfg = yaml.safe_load(f)

        # 初始化各模块
        self.extractor = TextExtractor(
            model_name=self.cfg["models"].get("whisper", "medium"),
            model_dir=self.cfg["models"].get("whisper_model_dir")
        )
        self.rewriter = TextRewriter(
            provider=self.cfg["llm"].get("provider", "ollama"),
            model=self.cfg["llm"].get("model", "qwen2.5:14b"),
            api_base=self.cfg["llm"].get("api_base", "http://localhost:11434/v1"),
            api_key=self.cfg["llm"].get("api_key", "ollama")
        )
        self.voice_cloner = VoiceCloner(
            cosyvoice_dir=self.cfg["models"].get("cosyvoice_dir")
        )
        self.digital_human = DigitalHuman(
            sadtalker_dir=self.cfg["models"].get("sadtalker_dir")
        )
        self.composer = VideoComposer(
            width=self.cfg["composer"].get("width", 1080),
            height=self.cfg["composer"].get("height", 1920),
            fps=self.cfg["composer"].get("fps", 30),
            subtitle_font=self.cfg["composer"].get("subtitle_font"),
            subtitle_font_size=self.cfg["composer"].get("subtitle_font_size", 28),
            bgm_volume=self.cfg["composer"].get("bgm_volume", 0.15),
        )
        self.publisher = VideoPublisher()

        # 输出目录
        self.output_dir = self.cfg["output"].get("dir", "./output")
        self.keep_intermediate = self.cfg["output"].get("keep_intermediate", False)

        # 工作目录
        self.work_dir = self.cfg["system"].get("work_dir", "./workspace")

    def run(
        self,
        input_video: str,
        avatar_image: str,
        reference_audio: Optional[str] = None,
        bgm_path: Optional[str] = None,
        rewrite_style: str = "default",
        title: Optional[str] = None,
        tags: Optional[list] = None,
        platforms: Optional[list] = None,
        progress_callback: Optional[callable] = None
    ) -> dict:
        """
        执行完整流水线

        Args:
            input_video: 对标视频路径
            avatar_image: 数字人照片/视频路径
            reference_audio: 参考音频（声音克隆用）
            bgm_path: 背景音乐路径
            rewrite_style: 文案风格
            title: 视频标题
            tags: 话题标签
            platforms: 发布平台列表
            progress_callback: 进度回调 (step_name, progress_pct)

        Returns:
            {"video": "最终视频路径", "cover": "封面路径", ...}
        """
        # 创建任务专属输出目录
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        task_dir = os.path.join(self.output_dir, timestamp)
        os.makedirs(task_dir, exist_ok=True)

        print(f"\n{'='*60}")
        print(f"  视频一键通 — 开始执行")
        print(f"  任务目录: {task_dir}")
        print(f"{'='*60}\n")

        results = {}
        start_time = time.time()

        # ==========================================
        # 步骤 ①：文案提取
        # ==========================================
        self._progress(progress_callback, "文案提取", 5)
        print("\n[步骤 1/6] 提取文案...")
        extract_result = self.extractor.extract(input_video, task_dir)
        original_text = extract_result["text"]
        srt_path = extract_result["srt"]

        print(f"  提取文案 ({len(original_text)} 字):")
        print(f"  {original_text[:200]}...")
        results["original_text"] = original_text
        results["srt_path"] = srt_path

        # ==========================================
        # 步骤 ②：文案仿写
        # ==========================================
        self._progress(progress_callback, "文案仿写", 20)
        print("\n[步骤 2/6] 仿写文案...")
        rewritten_text = self.rewriter.rewrite_with_style(original_text, rewrite_style)

        # 保存文案
        text_file = os.path.join(task_dir, "script.txt")
        with open(text_file, "w", encoding="utf-8") as f:
            f.write(f"=== 原始文案 ===\n{original_text}\n\n=== 仿写文案 ===\n{rewritten_text}\n")

        print(f"  仿写文案 ({len(rewritten_text)} 字):")
        print(f"  {rewritten_text[:200]}...")
        results["rewritten_text"] = rewritten_text

        # ==========================================
        # 步骤 ③：声音克隆
        # ==========================================
        self._progress(progress_callback, "声音克隆", 35)
        print("\n[步骤 3/6] 声音克隆...")
        speech_path = os.path.join(task_dir, "speech.wav")
        speech_result = self.voice_cloner.clone(
            text=rewritten_text,
            reference_audio=reference_audio,
            output_path=speech_path,
            voice_sample_text=original_text[:100] if not reference_audio else None
        )
        results["speech_path"] = speech_result
        print(f"  语音已生成: {speech_result}")

        # ==========================================
        # 步骤 ④：数字人渲染
        # ==========================================
        self._progress(progress_callback, "数字人渲染", 50)
        print("\n[步骤 4/6] 数字人口播渲染...")
        avatar_path = os.path.join(task_dir, "avatar.mp4")
        avatar_result = self.digital_human.render(
            image_path=avatar_image,
            audio_path=speech_result,
            output_path=avatar_path
        )
        results["avatar_path"] = avatar_result
        print(f"  数字人视频: {avatar_result}")

        # ==========================================
        # 步骤 ⑤：视频合成
        # ==========================================
        self._progress(progress_callback, "视频合成", 75)
        print("\n[步骤 5/6] 视频合成...")

        # 如果没指定 BGM，随机从 assets/bgm 选一个
        if bgm_path is None:
            bgm_dir = "./assets/bgm"
            bgm_files = list(Path(bgm_dir).glob("*.mp3")) if os.path.isdir(bgm_dir) else []
            if bgm_files:
                import random
                bgm_path = str(random.choice(bgm_files))
                print(f"  自动选择 BGM: {bgm_path}")

        compose_result = self.composer.compose(
            video_path=avatar_result,
            audio_path=speech_result,
            srt_path=srt_path,
            bgm_path=bgm_path,
            title=title or "精彩内容",
            output_dir=task_dir,
            generate_cover=True
        )
        results["final_video"] = compose_result["video"]
        results["cover"] = compose_result.get("cover")
        print(f"  最终视频: {compose_result['video']}")

        # ==========================================
        # 步骤 ⑥：自动发布
        # ==========================================
        self._progress(progress_callback, "自动发布", 90)

        if platforms:
            print(f"\n[步骤 6/6] 自动发布到: {', '.join(platforms)}...")
            platform_configs = {}
            for p in platforms:
                if p in self.cfg.get("platforms", {}):
                    platform_configs[p] = self.cfg["platforms"][p]

            if platform_configs:
                publish_results = self.publisher.publish_multi(
                    video_path=compose_result["video"],
                    platforms=platform_configs,
                    title=title or "精彩内容",
                    tags=tags
                )
                results["publish_results"] = publish_results

                success_count = sum(1 for r in publish_results if r["success"])
                print(f"\n  发布完成: {success_count}/{len(publish_results)} 成功")
            else:
                print("  未配置发布平台，跳过")
        else:
            print("\n[步骤 6/6] 跳过自动发布（未指定平台）")

        # ==========================================
        # 完成
        # ==========================================
        self._progress(progress_callback, "完成", 100)

        elapsed = time.time() - start_time
        print(f"\n{'='*60}")
        print(f"  全部完成! 耗时 {elapsed:.1f} 秒")
        print(f"  最终视频: {compose_result['video']}")
        if results.get("cover"):
            print(f"  封面图片: {results['cover']}")
        print(f"{'='*60}\n")

        # 清理中间产物
        if not self.keep_intermediate:
            self._cleanup(task_dir)

        return results

    def _progress(self, callback, step: str, pct: int):
        """进度回调"""
        if callback:
            callback(step, pct)

    def _cleanup(self, task_dir: str):
        """清理中间产物"""
        keep = ["script.txt", "cover.jpg"]
        task_path = Path(task_dir)
        for item in task_path.iterdir():
            if item.name.endswith(".mp4") and "final" not in item.stem.lower():
                item.unlink()
            elif item.suffix in [".wav", ".srt"] and item.name not in keep:
                item.unlink()


# ============================================
# CLI 入口
# ============================================

@click.command()
@click.option("--config", "-c", default="config.yaml", help="配置文件路径")
@click.option("--input", "-i", required=True, help="对标视频路径")
@click.option("--avatar", "-a", required=True, help="数字人照片/视频")
@click.option("--voice", "-v", default=None, help="参考音频（声音克隆用）")
@click.option("--bgm", "-b", default=None, help="背景音乐路径")
@click.option("--style", "-s", default="default",
              type=click.Choice(["default", "urgent", "story", "professional"]),
              help="文案风格")
@click.option("--title", "-t", default=None, help="视频标题")
@click.option("--tags", default=None, help="话题标签，逗号分隔")
@click.option("--platform", "-p", multiple=True,
              type=click.Choice(["douyin", "kuaishou", "xiaohongshu", "bilibili"]),
              help="发布平台（可多选）")
@click.option("--no-publish", is_flag=True, help="禁用自动发布")
@click.option("--output", "-o", default=None, help="输出目录（覆盖配置文件）")
def main(config, input, avatar, voice, bgm, style, title, tags, platform, no_publish, output):
    """
    视频一键通 — AI 数字人口播视频自动化生成

    对标视频 → 提取文案 → AI仿写 → 声音克隆 → 数字人口播 → 合成发布
    """
    pipeline = Pipeline(config_path=config)

    if output:
        pipeline.output_dir = output

    # 解析标签
    tag_list = [t.strip() for t in tags.split(",")] if tags else None

    # 发布平台
    platforms = list(platform) if platform and not no_publish else None

    # 执行
    result = pipeline.run(
        input_video=input,
        avatar_image=avatar,
        reference_audio=voice,
        bgm_path=bgm,
        rewrite_style=style,
        title=title,
        tags=tag_list,
        platforms=platforms
    )

    # 输出结果摘要
    print(f"\n📦 产物清单:")
    print(f"  原始文案: {result.get('original_text', '')[:50]}...")
    print(f"  仿写文案: {result.get('rewritten_text', '')[:50]}...")
    print(f"  合成语音: {result.get('speech_path', 'N/A')}")
    print(f"  最终视频: {result.get('final_video', 'N/A')}")
    if result.get("cover"):
        print(f"  封面图片: {result['cover']}")


if __name__ == "__main__":
    main()
