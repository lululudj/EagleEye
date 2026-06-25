# 鹰眼 EagleEye — LLM 长文本逻辑架构校验 Agent

鹰眼是一个轻量级 Python 工具，对 LLM 生成的**长文本**进行**逻辑架构层面的自动化校验**。

## 设计哲学

> **鹰眼不读全文，只看骨架。**
> 
> 它像一个架构审稿人——扫描文本的逻辑结构（标题层级、段落分布、过渡标记），
> 发现结构性问题就用「红笔」圈出，交给 LLM 针对性重写。

### 它能发现什么

| 异常类型 | 符号 | 说明 |
|---------|------|------|
| **突出** 🔴 | Prominence | 某节篇幅异常膨胀或过于单薄 |
| **异位** 🔴 | Displacement | 内容出现在不该在的位置（如"历史"在"前沿"之后） |
| **跳跃** 🔴 | Jump | 缺乏过渡的突然转折 |
| **不合逻辑** 🔴 | Illogical | 逻辑断层或矛盾 |
| **结构缺陷** 🟡 | Structure | 空骨架节、层级混乱、单一子节点 |

## 安装

```bash
# 从源码安装
pip install -e .
```

## 快速使用

### Python API

```python
from eagle_eye.orchestrator import EagleEyeVerifier

verifier = EagleEyeVerifier()
result = verifier.verify(long_text)

# 1. 人类可读报告
print(result.human_readable)

# 2. LLM 重写指令（可直接喂给 LLM 进行针对性修改）
print(result.llm_prompt)

# 3. 红笔标注原文（原文本中嵌入标注）
print(result.annotated_text)

# 4. 统计
print(f"发现 {result.findings_count} 个问题")
```

### CLI

```bash
# 基本校验
eagle_eye check document.txt

# 输出 LLM 重写指令
eagle_eye check document.txt --format llm

# 输出红笔标注原文
eagle_eye check document.txt --format annotated

# 保存到文件
eagle_eye check document.txt --format all -o report.txt
```

## 工作流程

```
                  ┌──────────────┐
                  │   长文本输入   │
                  └──────┬───────┘
                         │
                  ┌──────▼───────┐
                  │   骨架解析器   │  ← 只看标题层级 + 段落分布 + 过渡标记
                  │ SkeletonParser│
                  └──────┬───────┘
                         │
                  ┌──────▼───────┐
                  │  架构分析器    │  ← 检查突出/异位/跳跃/结构
                  │Arch Analyzer │
                  └──────┬───────┘
                         │
                  ┌──────▼───────┐
                  │  红笔标注引擎  │  ← 在原文本中嵌入标注
                  │  RedPen       │
                  └──────┬───────┘
                         │
          ┌──────────────┼──────────────┐
          │              │              │
    ┌─────▼────┐  ┌─────▼────┐  ┌─────▼────┐
    │人类可读报告│  │红笔标注原文│  │LLM重写提示│
    └──────────┘  └──────────┘  └──────────┘
                                        │
                                  ┌─────▼────┐
                                  │  LLM 重写 │
                                  │ 返回修正稿 │
                                  └──────────┘
```

## 术语说明

- **骨架 (Skeleton)**: 文本的逻辑结构抽象，包含标题树、段落序列、过渡标记
- **红笔标注 (Annotation)**: 在原文问题区域插入 `【鹰眼标注】` 标记，类似老师的红笔圈出
- **LLM 重写提示**: 结构化的问题描述 + 修改建议，供 LLM 定位并重写问题区域

## 项目结构

```
eagle_eye/
├── __init__.py           # 包入口
├── __main__.py           # python -m eagle_eye
├── cli.py                # CLI 命令行
├── models.py             # 数据模型（Skeleton, Finding, 等）
├── orchestrator.py       # 校验编排器
├── core/
│   ├── skeleton_parser.py    # 骨架解析器
│   └── architecture_analyzer.py  # 架构分析器
├── annotators/
│   └── red_pen.py        # 红笔标注引擎
└── io/
    └── llm_interface.py  # (可选) LLM API 接口
```
