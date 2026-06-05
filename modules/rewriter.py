"""
模块 ②：文案仿写 — 基于 LLM（Ollama / OpenAI API）
对提取的文案进行语义仿写、结构重组
"""

import os
from typing import Optional
from openai import OpenAI

# 默认 Prompt 模板
DEFAULT_REWRITE_PROMPT = """你是一个专业的短视频口播文案写手。

请根据以下参考文案，进行语义级仿写：
- 保留原文的核心信息点和关键数据
- 重新组织语言结构，避免和原文雷同
- 语言风格口语化，适合真人出镜口播，有感染力
- 适当添加语气词和过渡句，让表达更自然
- 用 "//" 标记1-2秒的停顿点
- 控制总字数在原文 ±15% 范围内

请直接输出仿写后的文案，不要加任何解释说明。

参考文案：
{original_text}

仿写文案："""


class TextRewriter:
    """LLM 文案仿写器"""

    def __init__(
        self,
        provider: str = "ollama",
        model: str = "qwen2.5:14b",
        api_base: str = "http://localhost:11434/v1",
        api_key: str = "ollama",
        prompt_template: Optional[str] = None
    ):
        self.provider = provider
        self.model = model
        self.client = OpenAI(base_url=api_base, api_key=api_key)
        self.prompt_template = prompt_template or DEFAULT_REWRITE_PROMPT

    def rewrite(
        self,
        original_text: str,
        custom_instruction: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048
    ) -> str:
        """
        仿写文案

        Args:
            original_text: 原始文案
            custom_instruction: 额外的仿写要求（可选）
            temperature: 创意度
            max_tokens: 最大输出长度

        Returns:
            仿写后的文案
        """
        # 构建 Prompt
        prompt = self.prompt_template.format(original_text=original_text)
        if custom_instruction:
            prompt += f"\n\n额外要求：{custom_instruction}"

        print(f"[Rewriter] 调用 {self.provider}/{self.model} 进行文案仿写...")
        print(f"[Rewriter] 原文 {len(original_text)} 字")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )

        rewritten = response.choices[0].message.content.strip()
        print(f"[Rewriter] 仿写完成，{len(rewritten)} 字")

        return rewritten

    def rewrite_with_style(
        self,
        original_text: str,
        style: str = "default"
    ) -> str:
        """
        按风格仿写

        Args:
            original_text: 原始文案
            style: 风格 — "default" | "urgent"(紧迫感) | "story"(讲故事) | "professional"(专业)
        """
        style_instructions = {
            "default": "",
            "urgent": "制造紧迫感，多用感叹句式，强调限时/限量，催促用户行动。",
            "story": "用讲故事的方式叙述，可以先设置悬念再揭晓答案，有情节起伏。",
            "professional": "使用专业术语但不晦涩，展示数据支撑，突显专业度和可信度。"
        }
        instruction = style_instructions.get(style, "")
        return self.rewrite(original_text, custom_instruction=instruction)


def run_rewrite(
    original_text: str,
    provider: str = "ollama",
    model: str = "qwen2.5:14b",
    api_base: str = "http://localhost:11434/v1",
    style: str = "default"
) -> str:
    """快捷函数"""
    rewriter = TextRewriter(
        provider=provider,
        model=model,
        api_base=api_base
    )
    return rewriter.rewrite_with_style(original_text, style)
