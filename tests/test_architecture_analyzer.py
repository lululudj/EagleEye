"""架构分析器测试。"""
from eagle_eye.core.skeleton_parser import SkeletonParser
from eagle_eye.core.architecture_analyzer import ArchitectureAnalyzer
from eagle_eye.models import FindingType


def analyze(text):
    return ArchitectureAnalyzer().analyze(SkeletonParser().parse(text))


def types_in(findings):
    return {f.type for f in findings}


# ── PROMINENCE 突出 ───────────────────────────────────

def test_prominence_too_long():
    text = "# 文档\n## A\n短内容\n## B\n" + "长内容" * 30
    findings = analyze(text)
    assert FindingType.PROMINENCE in types_in(findings)
    assert any("突出" in f.title for f in findings)


def test_prominence_too_short():
    text = "# 文档\n## A\n" + "长" * 100 + "\n## B\n" + "长" * 100 + "\n## C\n短"
    findings = analyze(text)
    assert any("过短" in f.title for f in findings)


# ── DISPLACEMENT 异位 ─────────────────────────────────

def test_displacement_level_jump():
    text = "# H1\n#### H4\n正文"
    findings = analyze(text)
    assert any(
        f.type == FindingType.DISPLACEMENT and "层级跳跃" in f.title
        for f in findings
    )


def test_displacement_prerequisite_order():
    # "背景" 应在 "方法" 之前
    text = "# 文档\n## 方法\n方法内容详解。\n## 背景\n背景内容详解。"
    findings = analyze(text)
    assert any(
        f.type == FindingType.DISPLACEMENT and "章节顺序异常" in f.title
        for f in findings
    )


# ── JUMP 跳跃 ─────────────────────────────────────────

def test_jump_between_siblings_without_transition():
    # A 节有 2 段且无过渡词，B 是 A 的兄弟 → 应触发 jump
    # 注意：避免使用"第一/第二"等会被识别为列举过渡词的文本
    text = "# 文档\n## A\n内容甲。\n内容乙。\n## B\n正文。"
    findings = analyze(text)
    assert any(
        f.type == FindingType.JUMP and "缺少过渡" in f.title
        for f in findings
    )


def test_jump_not_triggered_with_transition():
    text = "# 文档\n## A\n首先，第一点。\n其次，第二点。\n## B\n正文。"
    findings = analyze(text)
    assert not any(f.type == FindingType.JUMP for f in findings)


# ── ILLOGICAL 逻辑断层 ────────────────────────────────

def test_illogical_enumeration_not_fulfilled():
    text = "# 文档\n## A\n首先，我们讨论这一点。\n后面没有其他内容。"
    findings = analyze(text)
    assert any(
        f.type == FindingType.ILLOGICAL and "列举未完成" in f.title
        for f in findings
    )


def test_illogical_enumeration_fulfilled_no_warning():
    text = "# 文档\n## A\n首先，第一点。\n其次，第二点。\n最后，总结。"
    findings = analyze(text)
    assert not any(
        f.type == FindingType.ILLOGICAL and "列举未完成" in f.title
        for f in findings
    )


def test_illogical_number_promise_not_fulfilled():
    # 承诺"以下三个方面"但只有 1 段
    text = "# 文档\n## A\n以下三个方面展开论述。\n"
    findings = analyze(text)
    assert any(
        f.type == FindingType.ILLOGICAL and "承诺未兑现" in f.title
        for f in findings
    )


# ── STRUCTURE 结构缺陷 ────────────────────────────────

def test_structure_single_child():
    text = "# A\n## B\n正文"
    findings = analyze(text)
    assert any(
        f.type == FindingType.STRUCTURE and "单一子节" in f.title
        for f in findings
    )


def test_structure_empty_section():
    text = "# A\n## B\n\n## C\n正文"
    findings = analyze(text)
    assert any(
        f.type == FindingType.STRUCTURE and "空内容节" in f.title
        for f in findings
    )


def test_structure_missing_h1():
    text = "## A\n" + "字" * 600
    findings = analyze(text)
    assert any(
        f.type == FindingType.STRUCTURE and "缺少一级标题" in f.title
        for f in findings
    )


# ── 干净文本 ──────────────────────────────────────────

def test_clean_text_no_findings():
    text = (
        "# 文档\n"
        "## A 节\n"
        "首先，引言部分。\n"
        "其次，方法部分。\n"
        "## B 节\n"
        "总之，结论部分。"
    )
    findings = analyze(text)
    assert findings == []
