"""架构分析器：分析骨架中的逻辑异常。"""

from __future__ import annotations
import re
import statistics
from ..models import (
    Skeleton, Finding, FindingType, Severity, TextSpan, HeadingNode
)


class ArchitectureAnalyzer:
    """
    分析文本的逻辑骨架，发现结构异常。
    鹰眼的核心：不读内容，只看架构。
    """

    PREREQUISITE_TOPICS = {
        "背景": ["技术", "方法", "方案", "实现", "应用", "案例"],
        "引言": ["方法", "方案", "实现", "实验", "结果"],
        "概述": ["详细", "深入", "具体", "技术", "方法"],
        "历史": ["技术", "现状", "未来", "应用", "实现", "前沿"],
        "定义": ["方法", "方案", "实现", "应用"],
        "基础": ["高级", "深入", "具体", "应用"],
        "现状": ["未来", "展望", "趋势", "建议", "前沿"],
    }

    # 列举启动词 → 应当出现的后续词（任一即可）
    ENUMERATION_PAIRS = {
        "首先": ["其次", "最后", "再次", "接着"],
        "第一": ["第二", "第三"],
        "其一": ["其二", "其三"],
        "一方面": ["另一方面"],
    }

    # 数字承诺：抽取"以下/有/分 ... N ... 个方面/点/种/类/项/部分"中的 N
    _NUM_CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
              "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
    NUMBER_PROMISE_RE = re.compile(
        r"(?:以下|下面|有|分|分为|包含|包括|涵盖)[^\d一二三四五六七八九十]{0,6}"
        r"(\d|[一二三四五六七八九十])\s*"
        r"(?:个?\s*(?:方面|点|种|类|项|部分|大块|步骤|阶段|层次))"
    )

    def analyze(self, skeleton: Skeleton) -> list[Finding]:
        findings = []
        findings.extend(self._check_prominence(skeleton))
        findings.extend(self._check_displacement(skeleton))
        findings.extend(self._check_jumps(skeleton))
        findings.extend(self._check_illogical(skeleton))
        findings.extend(self._check_structure(skeleton))
        return findings

    # ── 突出检测 ──────────────────────────────────────────

    def _check_prominence(self, skeleton: Skeleton) -> list[Finding]:
        findings = []

        for heading in skeleton.headings:
            if not heading.parent:
                continue
            siblings = [c for c in heading.parent.children if c is not heading]
            if len(siblings) < 1:
                continue

            # 每个 sibling 的字数只算一次（_count_subtree_words 递归遍历整棵子树）
            sibling_words = [w for w in (self._count_subtree_words(s) for s in siblings)
                             if w > 0]
            if not sibling_words:
                continue

            own_words = self._count_subtree_words(heading)
            median = statistics.median(sibling_words)

            if own_words > median * 4 and median > 0:
                findings.append(Finding(
                    type=FindingType.PROMINENCE,
                    severity=Severity.WARNING,
                    span=TextSpan(
                        start_line=heading.line_number,
                        end_line=heading.content_line_end,
                        text_snippet=heading.title,
                    ),
                    title=f"篇幅突出：「{heading.title}」",
                    description=(
                        f"该节篇幅 ({own_words} 字) 是同级中位数 ({median:.0f} 字) 的 "
                        f"{own_words/median:.1f} 倍，可能存在过度扩展或冗余内容。"
                    ),
                    suggestion="考虑拆分或精简该节内容，保持同级章节篇幅均衡。",
                ))

            if heading.word_count > 0 and heading.word_count < median * 0.2 and median > 80:
                findings.append(Finding(
                    type=FindingType.PROMINENCE,
                    severity=Severity.WARNING,
                    span=TextSpan(
                        start_line=heading.line_number,
                        end_line=heading.content_line_end,
                        text_snippet=heading.title,
                    ),
                    title=f"篇幅过短：「{heading.title}」",
                    description=(
                        f"该节仅 {heading.word_count} 字，远少于同级中位数 ({median:.0f} 字)，"
                        f"内容可能过于单薄。"
                    ),
                    suggestion="考虑扩充该节内容或与相邻节合并。",
                ))

        return findings

    def _count_subtree_words(self, node: HeadingNode) -> int:
        total = node.word_count
        for child in node.children:
            total += self._count_subtree_words(child)
        return total

    # ── 异位检测 ──────────────────────────────────────────

    def _check_displacement(self, skeleton: Skeleton) -> list[Finding]:
        findings = []

        for i, heading in enumerate(skeleton.heading_sequence):
            # 层级跳跃
            if heading.parent:
                expected_level = heading.parent.level + 1
                if heading.level > expected_level + 1:
                    findings.append(Finding(
                        type=FindingType.DISPLACEMENT,
                        severity=Severity.ERROR,
                        span=TextSpan(
                            start_line=heading.line_number,
                            end_line=heading.line_number,
                            text_snippet=heading.title,
                        ),
                        title=f"层级跳跃：「{heading.title}」",
                        description=(
                            f"标题层级从 H{heading.parent.level} 直接跳到 H{heading.level}，"
                            f"跳过了 H{heading.parent.level + 1} 层。"
                        ),
                        suggestion=(
                            f"在「{heading.parent.title}」与「{heading.title}」之间"
                            f"补充 H{heading.parent.level + 1} 层级的过渡标题。"
                        ),
                    ))

            # 前置主题异位检测
            if i > 0:
                curr_title = heading.title
                for prereq_key, later_topics in self.PREREQUISITE_TOPICS.items():
                    if prereq_key in curr_title:
                        for j in range(i - 1, -1, -1):
                            prev_title = skeleton.heading_sequence[j].title
                            for later in later_topics:
                                if later in prev_title:
                                    findings.append(Finding(
                                        type=FindingType.DISPLACEMENT,
                                        severity=Severity.WARNING,
                                        span=TextSpan(
                                            start_line=skeleton.heading_sequence[j].line_number,
                                            end_line=heading.line_number,
                                            text_snippet=heading.title,
                                        ),
                                        title=(
                                            f"章节顺序异常："
                                            f"「{prereq_key}」应在「{prev_title}」之前"
                                        ),
                                        description=(
                                            f"「{curr_title}」类内容通常是"
                                            f"「{prev_title}」类内容的前提或背景，"
                                            f"但出现在其之后，可能导致读者缺乏必要上下文。"
                                        ),
                                        suggestion=(
                                            f"考虑将「{curr_title}」调整到"
                                            f"「{prev_title}」之前。"
                                        ),
                                    ))
                                    break
                            else:
                                continue
                            break

            # 相邻标题间的过渡段落检测
            if i > 0:
                prev = skeleton.heading_sequence[i - 1]
                gap_paras = [
                    p for p in skeleton.paragraphs
                    if prev.content_line_start <= p.line_number <= heading.content_line_start
                ]
                has_transition = any(p.is_transition for p in gap_paras)
                if len(gap_paras) > 5 and not has_transition:
                    findings.append(Finding(
                        type=FindingType.DISPLACEMENT,
                        severity=Severity.WARNING,
                        span=TextSpan(
                            start_line=prev.content_line_end,
                            end_line=heading.content_line_start,
                            text_snippet=prev.title,
                        ),
                        title=f"内容衔接断层",
                        description=(
                            f"「{prev.title}」和「{heading.title}」之间有 "
                            f"{len(gap_paras)} 段内容，但没有任何过渡或转折标记，"
                            f"内容衔接可能存在断层。"
                        ),
                        suggestion="检查这两节之间的内容归属，或增加过渡段落。",
                    ))

        return findings

    # ── 跳跃检测 ──────────────────────────────────────────

    def _check_jumps(self, skeleton: Skeleton) -> list[Finding]:
        findings = []

        for i in range(1, len(skeleton.heading_sequence)):
            curr = skeleton.heading_sequence[i]
            prev = skeleton.heading_sequence[i - 1]
            if curr.parent is prev:
                continue

            if curr.parent and prev.parent and curr.parent is prev.parent:
                # prev 节内的段落（prev.content_line_end 与 curr 标题行之间
                # 仅隔标题行本身，所以下界改用 prev.content_line_start 才能取到内容）
                gap_paras = [
                    p for p in skeleton.paragraphs
                    if prev.content_line_start <= p.line_number < curr.line_number
                ]
                trans_count = sum(1 for p in gap_paras if p.is_transition)
                if trans_count == 0 and len(gap_paras) >= 2:
                    findings.append(Finding(
                        type=FindingType.JUMP,
                        severity=Severity.WARNING,
                        span=TextSpan(
                            start_line=prev.content_line_end,
                            end_line=curr.content_line_start,
                            text_snippet=f"{prev.title} -> {curr.title}",
                        ),
                        title=(
                            f"章节间缺少过渡："
                            f"「{prev.title}」→「{curr.title}」"
                        ),
                        description=(
                            f"同级章节「{prev.title}」和「{curr.title}」相邻，"
                            f"「{prev.title}」内 {len(gap_paras)} 段内容均无过渡性语句。"
                        ),
                        suggestion="在章节间增加承上启下的过渡段落。",
                    ))

        return findings

    # ── 逻辑断层检测 ──────────────────────────────────────

    def _check_illogical(self, skeleton: Skeleton) -> list[Finding]:
        """
        检测骨架可观察的逻辑断层：
        - 列举启动词未兑现（"首先"无"其次/最后"等）
        - 数字承诺未兑现（"以下三个方面"但段落数不足）
        """
        findings = []

        for heading in skeleton.heading_sequence:
            section_paras = [
                p for p in skeleton.paragraphs
                if heading.content_line_start <= p.line_number <= heading.content_line_end
            ]
            if not section_paras:
                continue
            # 标题也纳入搜索范围，因承诺常出现在标题（如"三个方面看 X"）
            section_text = heading.title + "\n" + "\n".join(p.text for p in section_paras)

            # A. 列举启动词未兑现
            for starter, followers in self.ENUMERATION_PAIRS.items():
                if starter not in section_text:
                    continue
                if all(w not in section_text for w in followers):
                    findings.append(Finding(
                        type=FindingType.ILLOGICAL,
                        severity=Severity.WARNING,
                        span=TextSpan(
                            start_line=heading.line_number,
                            end_line=heading.content_line_end,
                            text_snippet=heading.title,
                        ),
                        title=f"列举未完成：「{heading.title}」",
                        description=(
                            f"该节出现列举启动词「{starter}」，"
                            f"但未找到对应的后续词（{', '.join(followers)}），"
                            f"列举结构不完整，读者可能期待后续内容。"
                        ),
                        suggestion=(
                            f"补充对应的后续项，或移除「{starter}」改用其他表达。"
                        ),
                    ))

            # B. 数字承诺未兑现
            for m in self.NUMBER_PROMISE_RE.finditer(section_text):
                n_str = m.group(1)
                if n_str.isdigit():
                    n = int(n_str)
                else:
                    n = self._NUM_CN.get(n_str)
                if not n:
                    continue
                # 该节直接下属段落数（不含子标题内容）作为粗略计数
                if len(section_paras) < n:
                    findings.append(Finding(
                        type=FindingType.ILLOGICAL,
                        severity=Severity.WARNING,
                        span=TextSpan(
                            start_line=heading.line_number,
                            end_line=heading.content_line_end,
                            text_snippet=heading.title,
                        ),
                        title=f"承诺未兑现：「{heading.title}」",
                        description=(
                            f"该节承诺「{m.group(0)}」（约 {n} 项），"
                            f"但实际仅有 {len(section_paras)} 段内容，"
                            f"可能存在遗漏。"
                        ),
                        suggestion=(
                            f"检查是否漏写了部分内容，或将承诺数字调整为实际数量。"
                        ),
                    ))
                    # 同一节多个承诺只报一次，避免噪声
                    break

        return findings

    # ── 结构缺陷检测 ──────────────────────────────────────

    def _check_structure(self, skeleton: Skeleton) -> list[Finding]:
        findings = []

        if not skeleton.headings:
            return findings

        has_h1 = any(h.level == 1 for h in skeleton.headings)
        if not has_h1 and skeleton.total_words > 500:
            findings.append(Finding(
                type=FindingType.STRUCTURE,
                severity=Severity.WARNING,
                span=TextSpan(start_line=0, end_line=0, text_snippet=""),
                title="缺少一级标题",
                description="全文超过 500 字但没有一级标题（H1），缺乏顶层组织结构。",
                suggestion="添加一个总标题作为 H1。",
            ))

        for heading in skeleton.headings:
            if len(heading.children) == 1:
                findings.append(Finding(
                    type=FindingType.STRUCTURE,
                    severity=Severity.WARNING,
                    span=TextSpan(
                        start_line=heading.children[0].line_number,
                        end_line=heading.children[0].line_number,
                        text_snippet=heading.children[0].title,
                    ),
                    title=f"单一子节：「{heading.children[0].title}」",
                    description=(
                        f"「{heading.title}」下只有一个子节。"
                        f"单一子节通常意味着组织结构不够细化。"
                    ),
                    suggestion="考虑合并回父节或拆分成多个子节。",
                ))

        # 空骨架节：有标题但没有任何正文内容的节
        for heading in skeleton.heading_sequence:
            if heading.word_count == 0 and not heading.children:
                findings.append(Finding(
                    type=FindingType.STRUCTURE,
                    severity=Severity.ERROR,
                    span=TextSpan(
                        start_line=heading.line_number,
                        end_line=heading.line_number,
                        text_snippet=heading.title,
                    ),
                    title=f"空内容节：「{heading.title}」",
                    description=(
                        f"「{heading.title}」标题下没有任何正文内容，"
                        f"仅存在标题骨架。"
                    ),
                    suggestion=(
                        f"为「{heading.title}」补充正文内容，或移除该空标题。"
                    ),
                ))

        for i in range(1, len(skeleton.heading_sequence)):
            curr = skeleton.heading_sequence[i]
            prev = skeleton.heading_sequence[i - 1]
            if curr.level < prev.level and curr.level < (prev.level - 1):
                is_higher_level = any(
                    a.level <= curr.level
                    for a in skeleton.heading_sequence[:i]
                )
                if not is_higher_level:
                    findings.append(Finding(
                        type=FindingType.STRUCTURE,
                        severity=Severity.ERROR,
                        span=TextSpan(
                            start_line=curr.line_number,
                            end_line=curr.line_number,
                            text_snippet=curr.title,
                        ),
                        title=f"标题层级混乱：「{curr.title}」",
                        description=(
                            f"H{curr.level} 标题出现在 H{prev.level} 之后，"
                            f"但之前没有同层级的标题建立结构上下文。"
                        ),
                        suggestion="检查标题层级是否归入正确的父级。",
                    ))

        max_depth = self._max_depth(skeleton.headings)
        if max_depth >= 5:
            findings.append(Finding(
                type=FindingType.STRUCTURE,
                severity=Severity.WARNING,
                span=TextSpan(start_line=0, end_line=0, text_snippet=""),
                title="标题层级过深",
                description=f"标题嵌套深度达到 {max_depth} 层，可能导致内容过于碎片化。",
                suggestion="考虑扁平化层级结构，最多使用 H1-H4。",
            ))

        return findings

    def _max_depth(self, nodes: list[HeadingNode]) -> int:
        if not nodes:
            return 0
        return 1 + max((self._max_depth(n.children) for n in nodes), default=0)
