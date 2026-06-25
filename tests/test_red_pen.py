"""红笔标注引擎测试。"""
from eagle_eye.annotators.red_pen import (
    annotate_text,
    format_findings_for_llm,
    format_findings_for_human,
)
from eagle_eye.models import (
    VerificationReport, Finding, FindingType, Severity, TextSpan,
)


def _make_finding(title="测试问题", start=2, end=4):
    return Finding(
        type=FindingType.PROMINENCE,
        severity=Severity.WARNING,
        span=TextSpan(start_line=start, end_line=end, text_snippet="片段"),
        title=title,
        description="这是一个测试问题。",
        suggestion="这是修改建议。",
    )


def _make_report(findings):
    return VerificationReport(findings=findings)


# ── annotate_text ─────────────────────────────────────

def test_annotate_text_empty_findings_returns_original():
    text = "第一行\n第二行"
    report = _make_report([])
    assert annotate_text(text, report) == text


def test_annotate_text_inserts_markers():
    text = "第0行\n第1行\n第2行\n第3行\n第4行"
    report = _make_report([_make_finding(start=2, end=3)])
    result = annotate_text(text, report)
    assert "【鹰眼标注】" in result
    assert "—标注区域开始—" in result
    assert "—标注区域结束—" in result
    assert "测试问题" in result


def test_annotate_text_includes_suggestion():
    text = "a\nb\nc\nd"
    report = _make_report([_make_finding()])
    result = annotate_text(text, report)
    assert "修改建议" in result
    assert "这是修改建议。" in result


# ── format_findings_for_llm ───────────────────────────

def test_llm_format_empty_report():
    report = _make_report([])
    result = format_findings_for_llm(report)
    assert "通过" in result


def test_llm_format_includes_problem_index():
    report = _make_report([_make_finding(title="问题甲"), _make_finding(title="问题乙")])
    result = format_findings_for_llm(report)
    assert "问题 #1" in result
    assert "问题 #2" in result
    assert "问题甲" in result
    assert "问题乙" in result
    assert "重写指令" in result


def test_llm_format_includes_line_range():
    report = _make_report([_make_finding(start=2, end=4)])
    result = format_findings_for_llm(report)
    # 行号显示为 1-indexed
    assert "第 3~5 行" in result


# ── format_findings_for_human ─────────────────────────

def test_human_format_empty_report():
    report = _make_report([])
    assert "通过" in format_findings_for_human(report)


def test_human_format_includes_summary_and_details():
    report = _make_report([_make_finding(title="问题甲")])
    result = format_findings_for_human(report)
    assert "鹰 眼 校 验 报 告" in result
    assert "发现问题：1 处" in result
    assert "问题甲" in result
