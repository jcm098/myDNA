"""
Tests for report_parser: parse_report, meta/sections/disclaimer extraction.
"""

import pytest
from pathlib import Path

from report_parser import parse_report


SAMPLE_REPORT = """# DNA Analysis Report (All SNPs)

**Sample:** Test Sample 2020
**SNPs processed:** 3

Only SNPs with interpretations are listed.

---

## rs12913832 — Eye color (blue)

- **Your genotype:** (G;G)
- **Interpretation:** Blue eye color is associated with this genotype.

---

## rs4988235 — Lactose tolerance

- **Your genotype:** (A;G)
- **Interpretation:** *(no SNPedia entry for this genotype)*

Other genotypes at this SNP:
  - (C;C): Lactose intolerance typically.
  - (T;T): Lactase persistent.

---

## rs99999 — SNP

- **Your genotype:** (A;A)
- **Interpretation:** Some risk of X (odds ratio 1.5).

---

## Disclaimer

This report is for genealogical and educational use only.
Consult a healthcare provider for health decisions.
"""


class TestParseReport:
    """Tests for parse_report() with string content (tmp file)."""

    @pytest.fixture
    def sample_report_path(self, tmp_path):
        p = tmp_path / "sample_report.md"
        p.write_text(SAMPLE_REPORT, encoding="utf-8")
        return p

    def test_parses_header_and_meta(self, sample_report_path):
        parsed = parse_report(sample_report_path)
        assert "DNA Analysis Report" in parsed["header"]
        assert parsed["meta"].get("sample") == "Test Sample 2020"
        assert parsed["meta"].get("snps_count") == "3"

    def test_parses_sections(self, sample_report_path):
        parsed = parse_report(sample_report_path)
        sections = parsed["sections"]
        assert len(sections) == 3  # rs12913832, rs4988235, rs99999 (Disclaimer is not a SNP)
        assert sections[0]["rsid"] == "rs12913832"
        assert sections[0]["description"] == "Eye color (blue)"
        assert sections[0]["genotype"] == "(G;G)"
        assert "Blue eye" in (sections[0]["interpretation"] or "")
        assert sections[0]["category"] == "Eye color (blue)"

    def test_parses_other_genotypes(self, sample_report_path):
        parsed = parse_report(sample_report_path)
        rs4988235 = next(s for s in parsed["sections"] if s["rsid"] == "rs4988235")
        assert len(rs4988235["other_genotypes"]) == 2

    def test_uncategorized_snp(self, sample_report_path):
        parsed = parse_report(sample_report_path)
        rs99999 = next(s for s in parsed["sections"] if s["rsid"] == "rs99999")
        assert rs99999["category"] is None

    def test_parses_disclaimer(self, sample_report_path):
        parsed = parse_report(sample_report_path)
        assert parsed["disclaimer"] is not None
        assert "genealogical" in parsed["disclaimer"]
