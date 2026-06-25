"""LLM 接口：将鹰眼校验结果发送给 LLM 进行针对性重写。

提供两种使用方式：
1. 生成 LLM 提示词 → 用户自行调用 API
2. 集成 OpenAI API → 自动发送校验结果并接收重写文本
"""

from __future__ import annotations
from ..models import VerificationReport
from ..annotators.red_pen import format_findings_for_llm


def build_rewrite_prompt(report: VerificationReport, original_text: str) -> str:
    """构造完整的 LLM 重写指令"""
    findings_prompt = format_findings_for_llm(report)
    return (
        "你是一个文本编辑助手。请根据鹰眼校验结果，"
        "对原文进行针对性修改。\n\n"
        f"{findings_prompt}\n\n"
        "--- 原文 ---\n"
        f"{original_text}\n\n"
        "请输出修改后的完整文本。"
    )


# 可选：OpenAI API 集成
def rewrite_with_openai(
    api_key: str,
    report: VerificationReport,
    original_text: str,
    model: str = "gpt-4o",
    base_url: str | None = None,
) -> str:
    """使用 OpenAI API 进行自动重写（需安装 openai 包）"""
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("请先安装 openai 包: pip install openai")

    client = OpenAI(api_key=api_key, base_url=base_url)
    prompt = build_rewrite_prompt(report, original_text)

    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return resp.choices[0].message.content
