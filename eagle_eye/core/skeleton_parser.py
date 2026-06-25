"""骨架解析器：从原始文本中提取逻辑骨架。"""
from __future__ import annotations
import re
from ..models import Skeleton, HeadingNode, ParagraphNode


class SkeletonParser:
    """从文本中提取逻辑骨架——只看结构，不读内容。"""

    TRANSITION_MARKERS_ZH = [
        "但是", "然而", "不过", "可是", "却", "虽然", "尽管",
        "因此", "所以", "从而", "于是", "故而",
        "首先", "其次", "最后", "第一", "第二", "第三",
        "另一方面", "此外", "另外", "同时", "除此之外",
        "例如", "比如", "譬如", "也就是说",
        "总之", "综上所述", "总的来说", "概括而言",
        "特别", "尤其", "值得注意的是", "需要强调的是",
        "与此相反", "相反", "恰恰相反",
        "如果", "那么", "否则", "不然",
        "不仅", "而且", "甚至", "乃至",
        "实际上", "事实上", "本质上",
        "有趣的是", "令人惊讶的是",
    ]

    TRANSITION_TYPES = {
        "转折": ["但是", "然而", "不过", "可是", "却", "虽然", "尽管",
                 "与此相反", "相反", "恰恰相反"],
        "因果": ["因此", "所以", "从而", "于是", "故而"],
        "递进": ["不仅", "而且", "甚至", "乃至", "此外", "另外", "同时"],
        "列举": ["首先", "其次", "最后", "第一", "第二", "第三",
                 "另一方面", "例如", "比如"],
        "总结": ["总之", "综上所述", "总的来说", "概括而言"],
        "强调": ["特别", "尤其", "值得注意的是", "需要强调的是",
                 "实际上", "事实上"],
        "假设": ["如果", "那么", "否则", "不然"],
    }

    # ATX 标题：# Title
    _ATX_RE = re.compile(r"^(#{1,6})\s+(.+)$")
    # Setext 下划线
    _SETEXT_H1_RE = re.compile(r"^=+\s*$")
    _SETEXT_H2_RE = re.compile(r"^-+\s*$")
    # 中文数字
    _CN_NUM = r"[一二三四五六七八九十百]+"
    # 编号标题：正则 → 标题层级
    _NUMERED_RES = [
        (re.compile(rf"^第{_CN_NUM}章\s*(.+)$"), 1),
        (re.compile(rf"^第{_CN_NUM}[节部分条]\s*(.+)$"), 2),
        (re.compile(rf"^{_CN_NUM}、\s*(.+)$"), 2),
        (re.compile(rf"^（{_CN_NUM}）\s*(.+)$"), 3),
        (re.compile(r"^(\d+)[、.．]\s*(.+)$"), 2),
    ]

    def parse(self, text: str) -> Skeleton:
        # 去掉 BOM
        if text.startswith("\ufeff"):
            text = text[1:]

        lines = text.split("\n")
        skeleton = Skeleton()
        skeleton.total_lines = len(lines)
        skeleton.total_chars = len(text)
        skeleton.total_words = len(text.replace(" ", "").replace("\n", "").replace("\r", ""))

        heading_stack: list[HeadingNode] = []
        current_section: HeadingNode | None = None

        i = 0
        n = len(lines)
        while i < n:
            stripped = lines[i].strip()
            if not stripped:
                i += 1
                continue

            heading: HeadingNode | None = None
            consumed = 1

            # 1. ATX 标题：# Title
            heading = self._parse_atx_heading(stripped, i)

            # 2. Setext 标题：Title\n===== 或 Title\n-----
            if heading is None and i + 1 < n:
                se = self._parse_setext_heading(stripped, lines[i + 1].strip(), i)
                if se is not None:
                    heading, consumed = se

            # 3. 中文/数字编号标题
            if heading is None:
                heading = self._parse_numbered_heading(stripped, i)

            if heading is not None:
                if current_section:
                    current_section.content_line_end = i - 1
                self._place_in_tree(heading, heading_stack)
                skeleton.headings.append(heading)
                skeleton.heading_sequence.append(heading)
                current_section = heading
                heading.content_line_start = i + consumed
            else:
                para = self._parse_paragraph(stripped, i)
                if para:
                    skeleton.paragraphs.append(para)
                    if current_section:
                        current_section.word_count += para.word_count

            i += consumed

        if current_section:
            current_section.content_line_end = skeleton.total_lines - 1

        if not skeleton.headings:
            virtual = HeadingNode(
                level=0, title="(全文)", line_number=0,
                content_line_start=0, content_line_end=skeleton.total_lines - 1,
                word_count=skeleton.total_words,
            )
            skeleton.headings.append(virtual)
            skeleton.heading_sequence.append(virtual)

        return skeleton

    def _parse_atx_heading(self, line: str, line_num: int) -> HeadingNode | None:
        m = self._ATX_RE.match(line)
        if m:
            return HeadingNode(
                level=len(m.group(1)),
                title=m.group(2).strip(),
                line_number=line_num,
                char_start=0,
                char_end=len(line),
            )
        return None

    def _parse_setext_heading(
        self, text_line: str, underline: str, line_num: int
    ):
        """返回 (HeadingNode, consumed_lines) 或 None。"""
        # 上一行过长或为空，则视作普通段落而非标题
        if not text_line or len(text_line) > 60:
            return None
        if self._SETEXT_H1_RE.match(underline) and len(underline) >= 3:
            level = 1
        elif self._SETEXT_H2_RE.match(underline) and len(underline) >= 3:
            level = 2
        else:
            return None
        return (HeadingNode(
            level=level,
            title=text_line,
            line_number=line_num,
            char_start=0,
            char_end=len(text_line),
        ), 2)

    def _parse_numbered_heading(self, line: str, line_num: int) -> HeadingNode | None:
        # 编号标题一般较短，过长则视作段落，避免误判
        if len(line) > 60:
            return None
        for pattern, level in self._NUMERED_RES:
            m = pattern.match(line)
            if m:
                # 最后一个 pattern (阿拉伯数字) 有两个捕获组
                title = m.group(m.lastindex).strip()
                if not title:
                    continue
                return HeadingNode(
                    level=level,
                    title=title,
                    line_number=line_num,
                    char_start=0,
                    char_end=len(line),
                )
        return None

    def _parse_paragraph(self, line: str, line_num: int) -> ParagraphNode | None:
        wc = len(line.replace(" ", ""))
        trans_type = ""
        is_transition = False
        for marker in self.TRANSITION_MARKERS_ZH:
            if marker in line[:30]:
                is_transition = True
                for ttype, markers in self.TRANSITION_TYPES.items():
                    if marker in markers:
                        trans_type = ttype
                        break
                break
        topic = line.split("。")[0] if "。" in line else line[:50]
        return ParagraphNode(
            line_number=line_num, text=line, word_count=wc,
            is_transition=is_transition, transition_type=trans_type,
            topic_sentence=topic,
        )

    def _place_in_tree(self, node: HeadingNode, stack: list[HeadingNode]):
        while stack and stack[-1].level >= node.level:
            stack.pop()
        if stack:
            parent = stack[-1]
            parent.children.append(node)
            node.parent = parent
        stack.append(node)
