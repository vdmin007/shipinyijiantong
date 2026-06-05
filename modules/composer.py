"""
模块 ⑤：视频合成 — 基于 FFmpeg
数字人视频 + 语音 + 字幕 + BGM + 标题 → 最终成品
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
import random


class VideoComposer:
    """视频合成引擎"""

    def __init__(
        self,
        width: int = 1080,
        height: int = 1920,
        fps: int = 30,
        subtitle_font: Optional[str] = None,
        subtitle_font_size: int = 28,
        subtitle_color: str = "white",
        bgm_volume: float = 0.15,
        crf: int = 23
    ):
        self.width = width
        self.height = height
        self.fps = fps
        self.subtitle_font = subtitle_font or "/System/Library/Fonts/PingFang.ttc"
        self.subtitle_font_size = subtitle_font_size
        self.subtitle_color = subtitle_color
        self.bgm_volume = bgm_volume
        self.crf = crf

    def _resolve_font(self):
        """自动查找可用中文字体"""
        macos_fonts = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/Library/Fonts/Arial Unicode.ttf",
        ]
        for font in macos_fonts:
            if Path(font).exists():
                return font
        return self.subtitle_font

    def add_subtitles(
        self,
        video_path: str,
        srt_path: str,
        output_path: Optional[str] = None
    ) -> str:
        """
        给视频添加字幕（烧录进画面）

        Args:
            video_path: 输入视频
            srt_path: SRT 字幕文件
            output_path: 输出路径

        Returns:
            带字幕的视频路径
        """
        if output_path is None:
            stem = Path(video_path).stem
            output_path = os.path.join(os.path.dirname(video_path), f"{stem}_subbed.mp4")

        font = self._resolve_font()
        font_size = self.subtitle_font_size

        # SRT 路径中冒号和反斜杠需要转义
        escaped_srt = srt_path.replace("\\", "\\\\").replace(":", "\\:")

        print(f"[Composer] 烧录字幕...")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", (
                f"subtitles={escaped_srt}"
                f":force_style='FontSize={font_size}"
                f",PrimaryColour=&H00FFFFFF"
                f",OutlineColour=&H00000000"
                f",Outline=2"
                f",Alignment=2'"
            ),
            "-c:a", "copy",
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"[Composer] 字幕已添加: {output_path}")
            return output_path
        else:
            # FFmpeg 无 libass 时 subtitles 滤镜不可用，跳过
            print(f"[Composer] 字幕滤镜不可用，跳过烧录（SRT 文件可单独使用）")
            return video_path

    def add_title(
        self,
        video_path: str,
        title_text: str,
        output_path: Optional[str] = None,
        duration: int = 3
    ) -> str:
        """
        在视频顶部添加标题文字（前 N 秒）

        Args:
            video_path: 输入视频
            title_text: 标题文字
            output_path: 输出路径
            duration: 标题显示秒数

        Returns:
            带标题的视频路径
        """
        if output_path is None:
            stem = Path(video_path).stem
            output_path = os.path.join(os.path.dirname(video_path), f"{stem}_titled.mp4")

        font = self._resolve_font()
        # 转义单引号
        safe_title = title_text.replace("'", "'\\\\''")

        print(f"[Composer] 添加标题: {title_text[:30]}...")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", (
                f"drawtext="
                f"text='{safe_title}'"
                f":fontfile='{font}'"
                f":fontsize=36"
                f":fontcolor=white"
                f":box=1"
                f":boxcolor=black@0.4"
                f":boxborderw=10"
                f":x=(w-text_w)/2"
                f":y=h*0.08"
                f":enable='between(t,0,{duration})'"
            ),
            "-c:a", "copy",
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"[Composer] 标题已添加: {output_path}")
        return output_path

    def add_bgm(
        self,
        video_path: str,
        bgm_path: str,
        output_path: Optional[str] = None,
        bgm_volume: Optional[float] = None
    ) -> str:
        """
        叠加背景音乐

        Args:
            video_path: 输入视频
            bgm_path: 背景音乐文件
            output_path: 输出路径
            bgm_volume: BGM 音量比例

        Returns:
            带 BGM 的视频路径
        """
        if output_path is None:
            stem = Path(video_path).stem
            output_path = os.path.join(os.path.dirname(video_path), f"{stem}_bgm.mp4")

        vol = bgm_volume if bgm_volume is not None else self.bgm_volume

        print(f"[Composer] 叠加 BGM (音量 {vol*100}%)...")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", bgm_path,
            "-filter_complex",
            f"[1:a]volume={vol}[bgm];[0:a][bgm]amix=inputs=2:duration=first[aout]",
            "-map", "0:v",
            "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"[Composer] BGM 已添加: {output_path}")
        return output_path

    def resize_to_portrait(
        self,
        video_path: str,
        output_path: Optional[str] = None
    ) -> str:
        """
        将视频调整为竖屏 9:16 格式
        """
        if output_path is None:
            stem = Path(video_path).stem
            output_path = os.path.join(os.path.dirname(video_path), f"{stem}_9x16.mp4")

        print(f"[Composer] 调整为竖屏 {self.width}x{self.height}...")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", (
                f"scale={self.width}:{self.height}"
                f":force_original_aspect_ratio=decrease"
                f",pad={self.width}:{self.height}:(ow-iw)/2:(oh-ih)/2"
                f":color=black"
            ),
            "-c:a", "copy",
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"[Composer] 竖屏调整完成: {output_path}")
        return output_path

    def generate_cover(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        time_offset: float = 0.5
    ) -> str:
        """
        从视频截取封面图

        Args:
            video_path: 视频路径
            output_path: 输出路径
            time_offset: 截取时间点（秒）

        Returns:
            封面图片路径
        """
        if output_path is None:
            stem = Path(video_path).stem
            output_path = os.path.join(os.path.dirname(video_path), f"{stem}_cover.jpg")

        cmd = [
            "ffmpeg", "-y",
            "-ss", str(time_offset),
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"[Composer] 封面已生成: {output_path}")
        return output_path

    def compose(
        self,
        video_path: str,
        audio_path: Optional[str] = None,
        srt_path: Optional[str] = None,
        bgm_path: Optional[str] = None,
        title: Optional[str] = None,
        output_path: Optional[str] = None,
        output_dir: Optional[str] = None,
        generate_cover: bool = True
    ) -> dict:
        """
        完整合成流程

        Args:
            video_path: 数字人视频
            audio_path: 语音文件（如需替换原音频）
            srt_path: 字幕文件
            bgm_path: 背景音乐
            title: 标题文字
            output_path: 最终输出路径
            output_dir: 输出目录
            generate_cover: 是否生成封面

        Returns:
            {"video": "最终视频路径", "cover": "封面路径"}
        """
        work_dir = output_dir or os.path.dirname(video_path)
        os.makedirs(work_dir, exist_ok=True)

        current = video_path
        steps = []

        # 步骤 1：如果需要替换音频
        if audio_path and audio_path != video_path:
            tmp = os.path.join(work_dir, "step1_audio.mp4")
            cmd = [
                "ffmpeg", "-y",
                "-i", current,
                "-i", audio_path,
                "-c:v", "copy",
                "-c:a", "aac",
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-shortest",
                tmp
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            current = tmp
            steps.append("音频替换")
            print("[Composer] ✓ 音频替换")

        # 步骤 2：添加字幕（可能因 FFmpeg 配置跳过）
        if srt_path:
            try:
                current = self.add_subtitles(current, srt_path)
                steps.append("字幕")
            except Exception as e:
                print(f"[Composer] 字幕跳过: {e}")

        # 步骤 3：添加标题（可能因字体跳过）
        if title:
            try:
                current = self.add_title(current, title)
                steps.append("标题")
            except Exception as e:
                print(f"[Composer] 标题跳过: {e}")

        # 步骤 4：叠加 BGM
        if bgm_path:
            try:
                current = self.add_bgm(current, bgm_path)
                steps.append("BGM")
            except Exception as e:
                print(f"[Composer] BGM跳过: {e}")

        # 步骤 5：调整竖屏（可能因分辨率跳过）
        try:
            current = self.resize_to_portrait(current)
            steps.append("竖屏")
        except Exception as e:
            print(f"[Composer] 竖屏跳过: {e}")

        # 步骤 6：最终输出
        if output_path:
            os.rename(current, output_path)
            current = output_path

        # 步骤 7：生成封面
        cover_path = None
        if generate_cover:
            cover_path = os.path.join(work_dir, "cover.jpg")
            self.generate_cover(current, cover_path)

        print(f"[Composer] 合成完成 ({' → '.join(steps)})")
        print(f"[Composer] 最终视频: {current}")
        result = {"video": current, "cover": cover_path}
        return result


def run_compose(
    video_path: str,
    audio_path: Optional[str] = None,
    srt_path: Optional[str] = None,
    bgm_path: Optional[str] = None,
    title: Optional[str] = None,
    output_dir: Optional[str] = None
) -> dict:
    """快捷函数"""
    composer = VideoComposer()
    return composer.compose(
        video_path=video_path,
        audio_path=audio_path,
        srt_path=srt_path,
        bgm_path=bgm_path,
        title=title,
        output_dir=output_dir
    )
