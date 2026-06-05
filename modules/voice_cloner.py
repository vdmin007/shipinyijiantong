"""
模块 ③：声音克隆 — CosyVoice（首选）/ Fish-Speech（备选）
参考音频 → 提取音色 → 文本合成语音
"""

import os
import sys
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


class VoiceCloner:
    """
    声音克隆引擎
    优先使用 CosyVoice，安装失败时降级为系统 TTS
    """

    def __init__(self, cosyvoice_dir: Optional[str] = None):
        self.cosyvoice_dir = cosyvoice_dir or "./models/CosyVoice"
        self._available = None
        self._engine = None

    @property
    def available(self) -> bool:
        """检查 CosyVoice 是否可用"""
        if self._available is None:
            cosy_path = Path(self.cosyvoice_dir)
            self._available = cosy_path.exists() and (cosy_path / "cosyvoice").exists()
            if self._available:
                print("[VoiceCloner] CosyVoice 引擎可用")
            else:
                print("[VoiceCloner] CosyVoice 不可用，将使用备用引擎")
        return self._available

    def _get_cosyvoice(self):
        """懒加载 CosyVoice"""
        if self._engine is not None:
            return self._engine

        if not self.available:
            raise RuntimeError(
                "CosyVoice 未安装。请执行:\n"
                f"  git clone https://github.com/FunAudioLLM/CosyVoice.git {self.cosyvoice_dir}\n"
                f"  cd {self.cosyvoice_dir} && pip install -r requirements.txt"
            )

        sys.path.insert(0, self.cosyvoice_dir)
        try:
            from cosyvoice.cli.cosyvoice import CosyVoice, CosyVoice2
            print("[VoiceCloner] 加载 CosyVoice...")
            self._engine = CosyVoice2(
                f'{self.cosyvoice_dir}/pretrained_models/CosyVoice2-0.5B',
                load_jit=False,
                load_trt=False,
                fp16=False
            )
            print("[VoiceCloner] CosyVoice 加载完成")
        except Exception as e:
            print(f"[VoiceCloner] CosyVoice 加载失败: {e}")
            self._available = False
            raise
        finally:
            sys.path.pop(0)

        return self._engine

    def _tts_fallback(self, text: str, output_path: str):
        """备用方案：macOS 系统 say 命令 + ffmpeg"""
        print("[VoiceCloner] 使用备用 TTS (macOS say)...")
        aiff_path = output_path.replace(".wav", ".aiff")
        subprocess.run(["say", "-v", "Tingting", "-o", aiff_path, text], check=True)
        subprocess.run([
            "ffmpeg", "-y", "-i", aiff_path,
            "-ar", "16000", "-ac", "1", output_path
        ], check=True, capture_output=True)
        os.remove(aiff_path)
        print(f"[VoiceCloner] 备用 TTS 完成: {output_path}")

    def clone(
        self,
        text: str,
        reference_audio: Optional[str] = None,
        output_path: Optional[str] = None,
        voice_sample_text: Optional[str] = None
    ) -> str:
        """
        声音克隆 + 合成

        Args:
            text: 要合成的文本
            reference_audio: 参考音频（10-30秒），用于提取音色。为空时使用默认音色
            output_path: 输出路径
            voice_sample_text: 参考音频对应的文本（提升克隆精度）

        Returns:
            合成语音文件路径
        """
        if output_path is None:
            output_path = os.path.join(tempfile.gettempdir(), "speech.wav")

        # 尝试 CosyVoice
        if self.available:
            try:
                engine = self._get_cosyvoice()

                if reference_audio and os.path.exists(reference_audio):
                    print(f"[VoiceCloner] 零样本声音克隆: {reference_audio}")
                    # CosyVoice zero-shot inference
                    for i, j in enumerate(engine.inference_zero_shot(
                        text, voice_sample_text or "", reference_audio, stream=False
                    )):
                        # j 是生成的音频数据
                        import torchaudio
                        torchaudio.save(output_path, j['tts_speech'], 22050)
                        break
                else:
                    print("[VoiceCloner] 使用默认音色合成")
                    for i, j in enumerate(engine.inference_sft(text, "中文女", stream=False)):
                        import torchaudio
                        torchaudio.save(output_path, j['tts_speech'], 22050)
                        break

                print(f"[VoiceCloner] 语音合成完成: {output_path}")
                return output_path

            except Exception as e:
                print(f"[VoiceCloner] CosyVoice 调用失败，降级备用: {e}")

        # 备用方案
        self._tts_fallback(text, output_path)
        return output_path

    def batch_clone(
        self,
        texts: list,
        reference_audio: str,
        output_dir: str
    ) -> list:
        """批量声音克隆"""
        results = []
        for i, text in enumerate(texts):
            out = os.path.join(output_dir, f"speech_{i:03d}.wav")
            result = self.clone(text, reference_audio, out)
            results.append(result)
        return results


def run_voice_clone(
    text: str,
    reference_audio: Optional[str] = None,
    output_path: Optional[str] = None,
    cosyvoice_dir: Optional[str] = None
) -> str:
    """快捷函数"""
    cloner = VoiceCloner(cosyvoice_dir=cosyvoice_dir)
    return cloner.clone(text, reference_audio, output_path)
