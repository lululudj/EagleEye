"""编排器端到端测试。"""
from eagle_eye.orchestrator import EagleEyeVerifier


def test_verify_returns_result_with_all_fields():
    verifier = EagleEyeVerifier()
    result = verifier.verify("# 文档\n## A\n正文")
    assert hasattr(result, "human_readable")
    assert hasattr(result, "llm_prompt")
    assert hasattr(result, "annotated_text")
    assert hasattr(result, "report")
    assert hasattr(result, "skeleton")


def test_verify_clean_text_no_issues():
    verifier = EagleEyeVerifier()
    text = (
        "# 文档\n"
        "## A 节\n"
        "首先，引言。\n"
        "其次，方法。\n"
        "## B 节\n"
        "总之，结论。"
    )
    result = verifier.verify(text)
    assert not result.has_issues
    assert result.findings_count == 0
    assert "通过" in result.human_readable


def test_verify_problematic_text_has_issues():
    verifier = EagleEyeVerifier()
    text = "# 文档\n## A\n首先，开始。\n## B\n" + "长内容" * 50
    result = verifier.verify(text)
    assert result.has_issues
    assert result.findings_count > 0


def test_verify_annotation_can_be_disabled():
    verifier = EagleEyeVerifier()
    text = "# 文档\n## A\n正文"
    result = verifier.verify(text, enable_annotation=False)
    # 关闭标注后 annotated_text 应等于原文
    assert result.annotated_text == text


def test_verify_annotated_text_contains_marker_when_issues():
    verifier = EagleEyeVerifier()
    text = "# 文档\n## A\n首先，开始。\n## B\n" + "长内容" * 50
    result = verifier.verify(text)
    if result.has_issues:
        assert "【鹰眼标注】" in result.annotated_text


def test_print_summary_does_not_crash(capsys):
    verifier = EagleEyeVerifier()
    result = verifier.verify("# 文档\n正文")
    result.print_summary()
    captured = capsys.readouterr()
    assert captured.out  # 有输出
