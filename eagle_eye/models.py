"""数据模型：骨架、发现、标注等核心类型。"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class FindingType(Enum):
    """校验发现的异常类型"""
    PROMINENCE = "prominence"        # 突出：某部分篇幅/权重异常
    DISPLACEMENT = "displacement"    # 异位：内容出现在不该出现的位置
    JUMP = "jump"                    # 跳跃：缺乏过渡的突然转折
    ILLOGICAL = "illogical"          # 不合逻辑：逻辑断层或矛盾
    STRUCTURE = "structure"          # 结构缺陷：层级/顺序问题


class Severity(Enum):
    WARNING = "warning"
    ERROR = "error"


@dataclass
class TextSpan:
    """文本中的一个区间"""
    start_line: int
    end_line: int
    text_snippet: str = ""


@dataclass
class HeadingNode:
    """标题节点——骨架的核心单元"""
    level: int                  # h1=1, h2=2, ...
    title: str
    line_number: int
    char_start: int = 0
    char_end: int = 0
    content_line_start: int = 0   # 该节内容起始行
    content_line_end: int = 0     # 该节内容结束行
    children: list[HeadingNode] = field(default_factory=list)
    parent: Optional[HeadingNode] = None
    word_count: int = 0           # 该节字数


@dataclass
class ParagraphNode:
    """段落节点——骨架的细节单元"""
    line_number: int
    text: str
    word_count: int
    is_transition: bool = False      # 是否为过渡段
    transition_type: str = ""        # 转折/递进/总结/列举
    topic_sentence: str = ""         # 主题句（首句）


@dataclass
class Skeleton:
    """文本的逻辑骨架"""
    headings: list[HeadingNode] = field(default_factory=list)
    paragraphs: list[ParagraphNode] = field(default_factory=list)
    total_lines: int = 0
    total_chars: int = 0
    total_words: int = 0
    # 扁平化的标题路径（用于顺序分析）
    heading_sequence: list[HeadingNode] = field(default_factory=list)


@dataclass
class Finding:
    """一个校验发现（红笔圈出项）"""
    type: FindingType
    severity: Severity
    span: TextSpan
    title: str                     # 简短标题
    description: str               # 问题描述
    suggestion: str = ""           # 修改建议
    context_before: str = ""       # 前文上下文
    context_after: str = ""        # 后文上下文


@dataclass
class VerificationReport:
    """完整的校验报告"""
    findings: list[Finding] = field(default_factory=list)
    skeleton: Optional[Skeleton] = None
    
    def has_issues(self) -> bool:
        return len(self.findings) > 0
    
    def count_by_type(self) -> dict[str, int]:
        counts = {}
        for f in self.findings:
            counts[f.type.value] = counts.get(f.type.value, 0) + 1
        return counts
