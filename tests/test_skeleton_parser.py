"""骨架解析器测试。"""
from eagle_eye.core.skeleton_parser import SkeletonParser


def parse(text):
    return SkeletonParser().parse(text)


# ── ATX 标题 ──────────────────────────────────────────

def test_atx_h1():
    s = parse("# 标题\n正文")
    assert len(s.headings) == 1
    assert s.headings[0].level == 1
    assert s.headings[0].title == "标题"


def test_atx_multi_level():
    s = parse("# A\n## B\n### C\n正文")
    levels = [h.level for h in s.headings]
    assert levels == [1, 2, 3]


def test_atx_heading_sets_content_range():
    s = parse("# A\n段落一\n## B\n段落二")
    a = s.headings[0]
    assert a.content_line_start == 1
    # A 节在 B 出现时收尾，B 标题行是 2，所以 A 结束行是 1
    assert a.content_line_end == 1


# ── Setext 标题 ───────────────────────────────────────

def test_setext_h1():
    s = parse("标题\n===\n正文")
    assert len(s.headings) == 1
    assert s.headings[0].level == 1
    assert s.headings[0].title == "标题"


def test_setext_h2():
    s = parse("标题\n---\n正文")
    assert len(s.headings) == 1
    assert s.headings[0].level == 2


def test_setext_consumes_underline_line():
    # 下划线行不应被当作段落
    s = parse("标题\n===\n正文")
    assert all("===" not in p.text for p in s.paragraphs)


def test_setext_long_text_not_heading():
    # 上一行过长则视作段落
    long_line = "这是一个非常非常非常非常非常非常非常非常非常非常非常非常非常长的段落" * 2
    s = parse(f"{long_line}\n---\n正文")
    # 没有标题 → 创建虚拟节点
    assert s.headings[0].level == 0


# ── 中文/数字编号标题 ─────────────────────────────────

def test_chinese_numbered_heading():
    s = parse("一、引言\n正文")
    assert s.headings[0].level == 2
    assert s.headings[0].title == "引言"


def test_chapter_heading():
    s = parse("第一章 引言\n正文")
    assert s.headings[0].level == 1
    assert s.headings[0].title == "引言"


def test_section_heading():
    s = parse("第二节 方法\n正文")
    assert s.headings[0].level == 2


def test_paren_chinese_numbered():
    s = parse("（一）背景\n正文")
    assert s.headings[0].level == 3
    assert s.headings[0].title == "背景"


def test_arabic_numbered():
    s = parse("1. 引言\n正文")
    assert s.headings[0].level == 2
    assert s.headings[0].title == "引言"


def test_numbered_too_long_not_heading():
    # 超过 60 字符的编号行视作段落
    long_title = "1. " + "字" * 80
    s = parse(long_title)
    assert s.headings[0].level == 0  # 虚拟节点


# ── 过渡词识别 ────────────────────────────────────────

def test_transition_marker_recognized():
    s = parse("然而，情况并非如此。")
    p = s.paragraphs[0]
    assert p.is_transition
    assert p.transition_type == "转折"


def test_causal_transition():
    s = parse("因此，需要重新设计。")
    assert s.paragraphs[0].transition_type == "因果"


def test_non_transition_paragraph():
    s = parse("这是一段普通文字。")
    assert not s.paragraphs[0].is_transition


# ── 杂项 ──────────────────────────────────────────────

def test_bom_stripped():
    s = parse("\ufeff# 标题\n正文")
    assert s.headings[0].title == "标题"


def test_no_heading_creates_virtual_node():
    s = parse("纯文本无标题。")
    assert len(s.headings) == 1
    assert s.headings[0].level == 0
    assert s.headings[0].title == "(全文)"


def test_total_words_counts_non_whitespace():
    s = parse("# A\n你好 世界\n")
    # total_words 计所有非空白字符（含 markdown 符号如 #）
    assert s.total_words == len("#A你好世界")


def test_heading_tree_parent_child():
    s = parse("# A\n## B\n## C\n正文")
    a = s.headings[0]
    b, c = s.headings[1], s.headings[2]
    assert b.parent is a
    assert c.parent is a
    assert b in a.children and c in a.children
