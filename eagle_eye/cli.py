"""鹰眼 CLI 入口"""

from __future__ import annotations
import argparse
import sys
import json
from pathlib import Path

from .orchestrator import EagleEyeVerifier
from .models import VerificationReport


def _report_to_json(report: VerificationReport) -> str:
    """将校验报告序列化为 JSON 字符串。"""
    payload = {
        "findings_count": len(report.findings),
        "findings": [
            {
                "type": f.type.value,
                "severity": f.severity.value,
                "title": f.title,
                "description": f.description,
                "suggestion": f.suggestion,
                "start_line": f.span.start_line,
                "end_line": f.span.end_line,
                "text_snippet": f.span.text_snippet,
            }
            for f in report.findings
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(
        description="鹰眼 - 长文本逻辑架构校验 Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  eagle_eye check long_text.txt                      # 基本校验
  eagle_eye check long_text.txt --format llm         # 输出 LLM 可消费格式
  eagle_eye check long_text.txt --format annotated   # 输出红笔标注原文
  eagle_eye check long_text.txt --format json        # 输出 JSON 格式
  eagle_eye check long_text.txt -o report.txt        # 输出到文件
        """,
    )
    
    subparsers = parser.add_subparsers(dest="command")
    
    # check 命令
    check_parser = subparsers.add_parser("check", help="校验长文本")
    check_parser.add_argument("file", help="待校验的文本文件路径")
    check_parser.add_argument(
        "-f", "--format",
        choices=["human", "llm", "annotated", "json", "all"],
        default="human",
        help="输出格式 (默认: human)",
    )
    check_parser.add_argument(
        "-o", "--output",
        help="输出文件路径 (默认输出到终端)",
    )
    check_parser.add_argument(
        "--no-annotate",
        action="store_true",
        help="不生成红笔标注",
    )
    
    args = parser.parse_args()
    
    if args.command != "check":
        parser.print_help()
        sys.exit(1)
    
    # 读取文件
    path = Path(args.file)
    if not path.exists():
        print(f"错误：文件不存在 - {args.file}")
        sys.exit(1)
    
    text = path.read_text(encoding="utf-8")
    
    # 执行校验
    verifier = EagleEyeVerifier()
    result = verifier.verify(text, enable_annotation=not args.no_annotate)
    
    # 输出
    outputs = []

    if args.format == "all":
        outputs.append(("人类可读报告", result.human_readable))
        outputs.append(("LLM 重写提示", result.llm_prompt))
        outputs.append(("红笔标注原文", result.annotated_text))
        outputs.append(("JSON 报告", _report_to_json(result.report)))
    elif args.format == "json":
        outputs.append(("", _report_to_json(result.report)))
    else:
        output_map = {
            "human": result.human_readable,
            "llm": result.llm_prompt,
            "annotated": result.annotated_text,
        }
        outputs.append(("", output_map.get(args.format, result.human_readable)))
    
    # 写输出
    if args.output:
        out_path = Path(args.output)
        combined = "\n\n" + "=" * 60 + "\n\n".join(
            f"=== {label} ===\n\n{content}" if label else content
            for label, content in outputs
        )
        out_path.write_text(combined, encoding="utf-8")
        print(f"✅ 报告已保存至 {out_path.resolve()}")
        
        # 终端也打印摘要
        if hasattr(result, 'print_summary'):
            result.print_summary()
    else:
        for label, content in outputs:
            if label:
                print(f"\n{'=' * 60}")
                print(f"  {label}")
                print(f"{'=' * 60}")
            print(content)
        
        if hasattr(result, 'print_summary'):
            print()
            result.print_summary()


if __name__ == "__main__":
    main()
