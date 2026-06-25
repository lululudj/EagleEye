"""鹰眼校验编排器：协调骨架解析、架构分析、红笔标注的全流程。"""

from __future__ import annotations
from .core.skeleton_parser import SkeletonParser
from .core.architecture_analyzer import ArchitectureAnalyzer
from .annotators.red_pen import (
    annotate_text,
    format_findings_for_llm,
    format_findings_for_human,
)
from .models import VerificationReport, Skeleton


class EagleEyeVerifier:
    """
    鹰眼校验 Agent 主入口。
    
    使用方式：
        verifier = EagleEyeVerifier()
        report = verifier.verify(long_text)
        
        # 获取人类可读报告
        print(report.human_readable)
        
        # 获取 LLM 重写指令
        print(report.llm_prompt)
        
        # 获取红笔标注原文
        print(report.annotated_text)
    """
    
    def __init__(self):
        self.parser = SkeletonParser()
        self.analyzer = ArchitectureAnalyzer()
    
    def verify(self, text: str, enable_annotation: bool = True):
        """
        执行全流程校验。
        
        Args:
            text: 待校验的文本
            enable_annotation: 是否生成红笔标注原文
            
        Returns:
            VerificationResult 包含所有输出格式
        """
        # 1. 提取骨架
        skeleton = self.parser.parse(text)
        
        # 2. 架构分析
        findings = self.analyzer.analyze(skeleton)
        
        # 3. 生成报告
        report = VerificationReport(findings=findings, skeleton=skeleton)
        
        # 4. 生成各种输出格式
        human = format_findings_for_human(report)
        llm_prompt = format_findings_for_llm(report)
        annotated = annotate_text(text, report) if enable_annotation else text
        
        return VerificationResult(
            report=report,
            skeleton=skeleton,
            human_readable=human,
            llm_prompt=llm_prompt,
            annotated_text=annotated,
        )


class VerificationResult:
    """校验结果，包含多种输出格式"""
    
    def __init__(
        self,
        report: VerificationReport,
        skeleton: Skeleton,
        human_readable: str,
        llm_prompt: str,
        annotated_text: str,
    ):
        self.report = report
        self.skeleton = skeleton
        self.human_readable = human_readable
        self.llm_prompt = llm_prompt
        self.annotated_text = annotated_text
    
    @property
    def has_issues(self) -> bool:
        return self.report.has_issues()
    
    @property
    def findings_count(self) -> int:
        return len(self.report.findings)
    
    def print_summary(self):
        """打印简短摘要"""
        if not self.has_issues:
            print("✅ 鹰眼校验通过，未发现结构或逻辑异常。")
        else:
            by_type = self.report.count_by_type()
            summary = " | ".join(f"{k}: {v}" for k, v in by_type.items())
            print(f"🔍 发现 {self.findings_count} 个问题: {summary}")
