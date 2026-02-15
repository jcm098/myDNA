"""
Tests for deep_analyze: rule-based analysis, output structure. No LLM calls.
"""

import pytest
from pathlib import Path
from unittest.mock import patch

from report_parser import parse_report
from deep_analyze import run_rule_based_analysis, _snippet


SAMPLE_REPORT = """# DNA Analysis Report

**Sample:** Test
**SNPs processed:** 2

---

## rs12913832 — Eye color (blue)

- **Your genotype:** (G;G)
- **Interpretation:** Blue eye color is associated with this genotype.

---

## rs10754339 — SNP

- **Your genotype:** (A;G)
- **Interpretation:** A study found increased risk of breast cancer (odds ratio 1.45, CI: 1.1-1.9). Drug response may vary.

---

## Disclaimer

For educational use only.
"""


class TestRuleBasedAnalysis:
    """Tests for run_rule_based_analysis()."""

    @pytest.fixture
    def parsed_report(self, tmp_path):
        (tmp_path / "r.md").write_text(SAMPLE_REPORT, encoding="utf-8")
        return parse_report(tmp_path / "r.md")

    def test_produces_markdown_sections(self, parsed_report):
        lines = run_rule_based_analysis(parsed_report)
        text = "\n".join(lines)
        assert "Deeper analysis (rule-based)" in text
        assert "By topic" in text or "curated" in text.lower()
        assert "rs12913832" in text
        assert "rs10754339" in text

    def test_includes_risk_keyword_section(self, parsed_report):
        lines = run_rule_based_analysis(parsed_report)
        text = "\n".join(lines)
        assert "risk" in text.lower() or "association" in text.lower()

    def test_includes_drug_section_when_present(self, parsed_report):
        lines = run_rule_based_analysis(parsed_report)
        text = "\n".join(lines)
        assert "Drug" in text or "drug" in text


class TestSnippet:
    """Tests for _snippet()."""

    def test_short_text_unchanged(self):
        assert _snippet("hello world", 80) == "hello world"

    def test_long_text_truncated_with_ellipsis(self):
        long = " ".join(["word"] * 50)
        out = _snippet(long, 30)
        assert len(out) <= 35
        assert out.endswith("…")
