"""红笔标注引擎：将校验发现标注到原文上，生成 LLM 可消费的标注结果。"""

from __future__ import annotations
from ..models import Finding, FindingType, Severity, VerificationReport


# 每种异常类型的标注符号
ANNOTATION_MARKS = {
    FindingType.PROMINENCE:    ("🔴 [篇幅异常]", "突出"),
    FindingType.DISPLACEMENT:  ("🔴 [位置异常]", "异位"),
    FindingType.JUMP:          ("🔴 [逻辑跳跃]", "跳跃"),
    FindingType.ILLOGICAL:     ("🔴 [逻辑错误]", "不合逻辑"),
    FindingType.STRUCTURE:     ("🟡 [结构缺陷]", "结构"),
}


def _severity_label(sev: Severity) -> str:
    return "⚠ " if sev == Severity.WARNING else "❌ "


def _finding_mark(f: Finding) -> str:
    mark, _ = ANNOTATION_MARKS.get(f.type, ("🔍 [未知]", "未知"))
    return mark


def annotate_text(text: str, report: VerificationReport) -> str:
    """
    将校验发现以红笔标注的形式嵌入原文。
    
    在每个问题区域的开头插入标注标记，末尾插入恢复标记。
    输出格式适合直接交给 LLM 进行针对性重写。
    """
    if not report.findings:
        return text
    
    lines = text.split("\n")
    # 按行号从大到小排序（从后往前标注，避免行号偏移）
    sorted_findings = sorted(
        report.findings,
        key=lambda f: f.span.start_line,
        reverse=True,
    )
    
    for f in sorted_findings:
        start = f.span.start_line
        end = f.span.end_line
        
        mark = _finding_mark(f)
        sev = _severity_label(f.severity)
        
        # 在目标区域前插入标注头
        annotation_header = (
            f"\n【鹰眼标注】{sev}{mark} {f.title}\n"
            f"  问题描述：{f.description}\n"
        )
        if f.suggestion:
            annotation_header += f"  修改建议：{f.suggestion}\n"
        annotation_header += "  —标注区域开始—\n"
        
        annotation_footer = "\n  —标注区域结束—\n"
        
        # 插入标注
        if start < len(lines):
            lines[start] = annotation_header + lines[start]
        if end < len(lines):
            lines[end] = lines[end] + annotation_footer
    
    return "\n".join(lines)


def format_findings_for_llm(report: VerificationReport) -> str:
    """
    将校验发现格式化为 LLM 提示，交给 LLM 进行针对性重写。
    
    输出结构：
    - 总览
    - 每个发现的问题位置、类型、描述、上下文
    - 重写指令
    """
    if not report.findings:
        return "【鹰眼校验通过】未检测到结构或逻辑异常。"
    
    lines = [
        "【鹰眼校验报告】",
        f"共发现 {len(report.findings)} 个问题，请针对以下问题逐一批注重写：",
        "",
    ]
    
    for i, f in enumerate(report.findings, 1):
        mark, type_name = ANNOTATION_MARKS.get(f.type, ("", "未知"))
        lines.append(f"--- 问题 #{i} ---")
        lines.append(f"类型：{mark} {type_name}")
        lines.append(f"位置：第 {f.span.start_line+1}~{f.span.end_line+1} 行")
        lines.append(f"概要：{f.title}")
        lines.append(f"描述：{f.description}")
        if f.suggestion:
            lines.append(f"建议：{f.suggestion}")
        if f.span.text_snippet:
            lines.append(f'涉及标题/内容："{f.span.text_snippet}"')
        lines.append("")
    
    lines.append("=" * 40)
    lines.append("【重写指令】")
    lines.append("请根据上述标注，仅修改被标注的区域，保持其余部分不变。")
    lines.append("每个标注区域的修改请用「【修改 #{n}】」标记。")
    
    return "\n".join(lines)


def format_findings_for_human(report: VerificationReport) -> str:
    """格式化为人类可读的校验摘要"""
    if not report.findings:
        return "✅ 鹰眼校验通过，未发现结构或逻辑异常。"
    
    by_type = report.count_by_type()
    summary = ", ".join(f"{k}: {v}处" for k, v in sorted(by_type.items()))
    
    lines = [
        "=" * 50,
        "  鹰 眼 校 验 报 告",
        "=" * 50,
        f"发现问题：{len(report.findings)} 处",
        f"问题分布：{summary}",
        "",
    ]
    
    for i, f in enumerate(report.findings, 1):
        mark, type_name = ANNOTATION_MARKS.get(f.type, ("", "未知"))
        sev_str = "❌ " if f.severity == Severity.ERROR else "⚠️  "
        lines.append(f"{sev_str} #{i} [{type_name}] {f.title}")
        lines.append(f"   行 {f.span.start_line+1}-{f.span.end_line+1}")
        lines.append(f"   {f.description}")
        if f.suggestion:
            lines.append(f"   建议：{f.suggestion}")
        lines.append("")
    
    return "\n".join(lines)
