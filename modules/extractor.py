"""
模块 ①：文案提取 — 基于 OpenAI Whisper + FFmpeg
从对标视频中提取口播文案
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


class TextExtractor:
    """从视频中提取文案"""

    def __init__(self, model_name: str = "medium", model_dir: Optional[str] = None):
        """
        Args:
            model_name: Whisper 模型大小 (tiny/base/small/medium/large)
            model_dir: 模型下载目录，默认 ~/.cache/whisper
        """
        self.model_name = model_name
        self.model_dir = model_dir
        self._model = None

    def _get_model(self):
        """懒加载 Whisper 模型"""
        if self._model is None:
            import whisper
            print(f"[Extractor] 加载 Whisper 模型: {self.model_name}...")
            self._model = whisper.load_model(
                self.model_name,
                download_root=self.model_dir
            )
            print("[Extractor] 模型加载完成")
        return self._model

    def extract_audio(self, video_path: str, output_audio: Optional[str] = None) -> str:
        """
        用 FFmpeg 从视频中提取音频

        Args:
            video_path: 输入视频路径
            output_audio: 输出音频路径，默认自动生成

        Returns:
            音频文件路径
        """
        if output_audio is None:
            output_audio = Path(video_path).with_suffix(".wav").name
            output_audio = os.path.join(tempfile.gettempdir(), output_audio)

        print(f"[Extractor] 提取音频: {video_path} -> {output_audio}")
        cmd = [
            "ffmpeg", "-y", "-i", video_path,
            "-vn",                     # 不要视频流
            "-acodec", "pcm_s16le",   # 16-bit PCM
            "-ar", "16000",           # 16kHz 采样率
            "-ac", "1",               # 单声道
            output_audio
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"[Extractor] 音频提取完成: {output_audio}")
        return output_audio

    def transcribe(self, audio_path: str, language: Optional[str] = "zh") -> dict:
        """
        Whisper 语音转文字

        Args:
            audio_path: 音频文件路径
            language: 语言代码，None 为自动检测

        Returns:
            {"text": "完整文本", "segments": [...], "language": "zh"}
        """
        model = self._get_model()
        print(f"[Extractor] 开始语音转文字...")
        result = model.transcribe(
            audio_path,
            language=language,
            verbose=False
        )
        print(f"[Extractor] 转写完成，检测语言: {result.get('language', 'unknown')}")
        return result

    def generate_srt(self, segments: list, output_srt: str):
        """
        根据转写 segments 生成 SRT 字幕文件

        Args:
            segments: Whisper 返回的 segments 列表
            output_srt: 输出 SRT 文件路径
        """
        import srt
        from datetime import timedelta

        subs = []
        for i, seg in enumerate(segments, 1):
            start = timedelta(seconds=seg["start"])
            end = timedelta(seconds=seg["end"])
            subs.append(srt.Subtitle(
                index=i,
                start=start,
                end=end,
                content=seg["text"].strip()
            ))

        with open(output_srt, "w", encoding="utf-8") as f:
            f.write(srt.compose(subs))
        print(f"[Extractor] 字幕已生成: {output_srt}")

    def extract(self, video_path: str, output_dir: Optional[str] = None) -> dict:
        """
        完整提取流程：视频 → 音频 → 文字 + 字幕

        Args:
            video_path: 输入视频路径
            output_dir: 输出目录

        Returns:
            {"text": "文案文本", "srt": "字幕路径", "audio": "音频路径", "segments": [...]}
        """
        # 提取音频
        audio_path = self.extract_audio(video_path)

        # 确保输出目录存在
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # 语音转文字
        result = self.transcribe(audio_path)

        # 生成字幕
        srt_path = audio_path.replace(".wav", ".srt")
        if output_dir:
            srt_path = os.path.join(output_dir, "original.srt")
        self.generate_srt(result["segments"], srt_path)

        # 如果指定了输出目录，移动音频
        if output_dir:
            dst_audio = os.path.join(output_dir, "original.wav")
            os.rename(audio_path, dst_audio)
            audio_path = dst_audio

        return {
            "text": result["text"].strip(),
            "srt": srt_path,
            "audio": audio_path,
            "segments": result["segments"],
            "language": result.get("language", "zh")
        }


def run_extract(video_path: str, output_dir: str, model_name: str = "medium") -> dict:
    """快捷函数"""
    extractor = TextExtractor(model_name=model_name)
    return extractor.extract(video_path, output_dir)
