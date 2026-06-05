"""
模块 ④：数字人口播 — SadTalker（保底）/ MuseTalk（GPU）
照片 + 语音 → 数字人说话视频
"""

import os
import sys
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


class DigitalHuman:
    """
    数字人口播渲染引擎
    首选 SadTalker（macOS CPU 可跑），MuseTalk 需要 GPU
    """

    def __init__(self, sadtalker_dir: Optional[str] = None):
        self.sadtalker_dir = sadtalker_dir or "./models/SadTalker"
        self._available = None

    @property
    def available(self) -> bool:
        """检查 SadTalker 是否可用"""
        if self._available is None:
            sadtalker_path = Path(self.sadtalker_dir)
            self._available = (
                sadtalker_path.exists() and
                (sadtalker_path / "inference.py").exists()
            )
            if self._available:
                print("[DigitalHuman] SadTalker 引擎可用")
            else:
                print("[DigitalHuman] SadTalker 不可用")
        return self._available

    def _ensure_models(self):
        """确保预训练模型已下载"""
        checkpoint_dir = Path(self.sadtalker_dir) / "checkpoints"
        needed = [
            checkpoint_dir / "SadTalker_V0.0.2_256.safetensors",
            checkpoint_dir / "mapping_00229-model.pth.tar",
            checkpoint_dir / "facevid2vid_00189-model.pth.tar",
        ]
        missing = [f for f in needed if not f.exists()]
        if missing:
            raise RuntimeError(
                f"SadTalker 模型缺失: {missing}\n"
                f"请运行: cd {self.sadtalker_dir} && bash scripts/download_models.sh"
            )

    def render(
        self,
        image_path: str,
        audio_path: str,
        output_path: Optional[str] = None,
        enhancer: bool = False,
        still: bool = True,
        preprocess: str = "crop",
        size: int = 256
    ) -> str:
        """
        渲染数字人口播视频

        Args:
            image_path: 人物照片/视频路径
            audio_path: 合成语音路径
            output_path: 输出路径
            enhancer: 是否启用增强（GFPGAN，速度更慢）
            still: 静态图片模式（True）还是视频模式
            preprocess: 预处理方式 — "crop" | "resize" | "full"
            size: 人脸区域大小

        Returns:
            数字人视频路径
        """
        if output_path is None:
            output_path = os.path.join(
                tempfile.gettempdir(),
                f"avatar_{os.path.basename(audio_path).replace('.wav', '.mp4')}"
            )

        if not self.available:
            return self._fallback_render(image_path, audio_path, output_path)

        try:
            self._ensure_models()

            # 构建 SadTalker 命令
            sadtalker_dir = Path(self.sadtalker_dir)
            inference_script = sadtalker_dir / "inference.py"

            cmd = [
                sys.executable, str(inference_script),
                "--driven_audio", audio_path,
                "--source_image", image_path,
                "--result_dir", os.path.dirname(output_path),
                "--still" if still else "",
                "--preprocess", preprocess,
                "--size", str(size),
            ]
            if enhancer:
                cmd.append("--enhancer")
                cmd.append("gfpgan")

            # 过滤空字符串
            cmd = [c for c in cmd if c]

            print(f"[DigitalHuman] 渲染数字人...")
            print(f"[DigitalHuman] 命令: {' '.join(cmd)}")

            env = os.environ.copy()
            env["PYTHONPATH"] = str(sadtalker_dir)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=env,
                cwd=str(sadtalker_dir)
            )

            if result.returncode != 0:
                print(f"[DigitalHuman] SadTalker 错误: {result.stderr}")
                raise RuntimeError(result.stderr)

            # SadTalker 输出文件命名规则: {source_image_name}##{audio_name}.mp4
            img_stem = Path(image_path).stem
            audio_stem = Path(audio_path).stem
            expected_output = Path(os.path.dirname(output_path)) / f"{img_stem}##{audio_stem}.mp4"

            if expected_output.exists():
                # 重命名到目标路径
                os.rename(str(expected_output), output_path)

            print(f"[DigitalHuman] 渲染完成: {output_path}")
            return output_path

        except Exception as e:
            print(f"[DigitalHuman] SadTalker 调用失败，降级备用: {e}")
            return self._fallback_render(image_path, audio_path, output_path)

    def _fallback_render(self, image_path: str, audio_path: str, output_path: str) -> str:
        """
        备用方案：静态图片 + 音频合成视频
        """
        print("[DigitalHuman] 使用备用方案：静态图片 + 音频合成...")
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", image_path,
            "-i", audio_path,
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-shortest",
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"[DigitalHuman] 备用方案完成: {output_path}")
        return output_path


def run_digital_human(
    image_path: str,
    audio_path: str,
    output_path: Optional[str] = None,
    sadtalker_dir: Optional[str] = None
) -> str:
    """快捷函数"""
    dh = DigitalHuman(sadtalker_dir=sadtalker_dir)
    return dh.render(image_path, audio_path, output_path)
