"""鹰眼集成示例：展示完整工作流"""

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from eagle_eye.orchestrator import EagleEyeVerifier

# 加载示例文本（以本文件所在目录为基准定位，避免依赖 cwd）
_SAMPLE = Path(__file__).resolve().parent / "sample_report.txt"
with open(_SAMPLE, "r", encoding="utf-8") as f:
    text = f.read()

print("=" * 60)
print("  鹰眼 EagleEye — 长文本逻辑架构校验 Agent")
print("=" * 60)

# 步骤 1: 校验
verifier = EagleEyeVerifier()
result = verifier.verify(text)

print(f"\n📋 输入文本: {len(text)} 字, {len(text.split(chr(10)))} 行")
print(f"🔍 校验结果: 发现 {result.findings_count} 个问题")

if result.has_issues:
    print(f"\n问题分类:")
    for ftype, count in result.report.count_by_type().items():
        print(f"  - {ftype}: {count} 处")

    # 展示第一个问题的样例
    first = result.report.findings[0]
    print(f"\n--- 问题样例 #1 ---")
    print(f"  类型: {first.type.value}")
    print(f"  标题: {first.title}")
    print(f"  描述: {first.description}")
    print(f"  建议: {first.suggestion}")

    print(f"\n--- LLM 重写提示 (前 500 字) ---")
    print(result.llm_prompt[:500])
    print("...")
else:
    print("✅ 校验通过，未发现结构异常。")

print(f"\n{'=' * 60}")
print("  项目文件清单")
print(f"{'=' * 60}")
print("""
eagle_eye/
├── __init__.py              # 包入口
├── __main__.py              # python -m eagle_eye
├── cli.py                   # CLI 命令行
├── models.py                # 数据模型
├── orchestrator.py          # 主编排器
├── core/
│   ├── skeleton_parser.py      # 骨架解析器
│   └── architecture_analyzer.py # 架构分析器
├── annotators/
│   └── red_pen.py            # 红笔标注引擎
├── io/
│   ├── llm_interface.py      # LLM API 接口
│   └── __init__.py
├── setup.py                  # 安装配置
├── README.md                 # 说明文档
└── examples/
    └── sample_report.txt     # 示例文本
""")
