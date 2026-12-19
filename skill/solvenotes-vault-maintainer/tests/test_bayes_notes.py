import os
import re
from pathlib import Path

ROOT = Path(os.environ["SOLVENOTES_VAULT_ROOT"])


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def mentions_root_cases(text: str) -> bool:
    """Check for both parts of the explanation in the same sentence."""
    return bool(re.search(
        r"(?:边界|交点|孤立根)[^。！？\n]*可能[为有]\s*0、1、2\s*个"
        r"[^。！？\n]*多峰[^。！？\n]*更多(?:交点|根|[，；。]|$)",
        text,
    ))


def test_root_cases_distinguish_variants_from_a_fixed_count() -> None:
    assert mentions_root_cases("一维交点可能为0、1、2个，多峰时还可能有更多交点。")
    assert mentions_root_cases("孤立根可能有 0、1、2 个，多峰时可能更多。")
    assert not mentions_root_cases("一维边界总有两个交点。")
    assert not mentions_root_cases("交点可能为 0、1、2 个。多峰估计需要更多数据。")
    assert not mentions_root_cases("交点可能为 0、1、2 个，多峰估计需要更多数据。")


def test_bayes_decision_note_states_map_conditions_and_boundary_roots() -> None:
    text = _read("机器学习/10_贝叶斯决策理论.md")

    assert "Maximum A Posteriori" in text
    assert "Maximum posterior probability" not in text
    assert mentions_root_cases(text)
    assert "0–1 损失" in text
    assert "离散变量" in text and "连续变量" in text
    assert "\\sum_{\\mathbf{x}" in text and "\\int_{\\mathcal X}" in text


def test_rejection_threshold_documents_inclusive_equality() -> None:
    text = _read("机器学习26/03_第三章_贝叶斯分类器与风险决策.md")

    assert "\\le\\theta" in text
    assert "达到阈值也拒绝" in text
    assert "$\\theta=1$ 时所有样本都会被拒绝" in text
