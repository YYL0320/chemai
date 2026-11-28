"""豁免对齐测试(R3/D6):代码常量与 22 号文档 §7.1 表格逐条一致。

漂移在这里被拦截,而不是在安全审计时。
"""

from __future__ import annotations

import re
from pathlib import Path

from app.core.exemptions import EXEMPT_ENDPOINTS

DOC = (
    Path(__file__).resolve().parents[3]
    / "desigh" / "4.产品设计" / "22-权限分级与访问控制系统设计.md"
)


def _doc_exemptions() -> set[tuple[str, str]]:
    text = DOC.read_text(encoding="utf-8")
    section = text.split("**豁免清单**", 1)[1]
    pairs: set[tuple[str, str]] = set()
    for line in section.splitlines():
        match = re.match(r"\|\s*(\w+)\s*\|\s*`([^`]+)`\s*\|", line)
        if match:
            pairs.add((match.group(1).upper(), match.group(2)))
    return pairs


def test_doc_and_code_agree_on_exemptions():
    doc_pairs = _doc_exemptions()
    assert doc_pairs == set(EXEMPT_ENDPOINTS), (
        f"文档独有: {doc_pairs - set(EXEMPT_ENDPOINTS)}, "
        f"代码独有: {set(EXEMPT_ENDPOINTS) - doc_pairs}"
    )
