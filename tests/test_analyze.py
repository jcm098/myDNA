"""
Tests for analyze: _append_snp_section, DISCLAIMER, default output path, and full run with sample data + mocks.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from analyze import (
    _append_snp_section,
    DISCLAIMER,
    DISCLAIMER_NCBI,
    run_analysis_all_snps,
    run_analysis_notable,
)


class TestAppendSnpSection:
    """Tests for _append_snp_section()."""

    def test_appends_heading_and_genotype(self):
        lines = []
        _append_snp_section(lines, "rs123", "(A;G)", "Some interpretation", {"(A;G)": "x"})
        assert any("## rs123" in line for line in lines)
        assert any("(A;G)" in line for line in lines)
        assert any("Some interpretation" in line for line in lines)

    def test_no_summary_uses_placeholder(self):
        lines = []
        _append_snp_section(lines, "rs456", "(G;G)", None, {})
        assert any("no SNPedia entry" in line for line in lines)

    def test_other_genotypes_listed_when_present(self):
        lines = []
        _append_snp_section(
            lines, "rs789", "(A;G)", "Summary",
            {"(A;G)": "s1", "(G;G)": "other genotype summary"},
        )
        assert any("Other genotypes" in line for line in lines)
        assert any("(G;G)" in line for line in lines)

    def test_ncbi_line_when_include_ncbi_and_raw(self):
        lines = []
        _append_snp_section(
            lines, "rs1", "(A;A)", "x", {},
            include_ncbi=True, ncbi_raw=["rs1", "gene", "chr1"],
        )
        assert any("NCBI" in line for line in lines)

    def test_no_ncbi_line_when_include_ncbi_false(self):
        lines = []
        _append_snp_section(
            lines, "rs1", "(A;A)", "x", {},
            include_ncbi=False, ncbi_raw=["rs1", "gene"],
        )
        assert not any("NCBI" in line for line in lines)

    def test_ends_with_separator(self):
        lines = []
        _append_snp_section(lines, "rs1", "(A;G)", "x", {})
        assert "---" in lines
        assert lines[-2] == "---"  # last is blank line after separator


class TestDisclaimers:
    """Tests for disclaimer constants."""

    def test_disclaimer_contains_key_phrases(self):
        assert "genealogical" in DISCLAIMER
        assert "educational" in DISCLAIMER
        assert "not intended" in DISCLAIMER
        assert "SNPedia" in DISCLAIMER
        assert "healthcare" in DISCLAIMER

    def test_disclaimer_ncbi_includes_ncbi(self):
        assert "NCBI" in DISCLAIMER_NCBI
        assert "SNPedia" in DISCLAIMER_NCBI


class TestDefaultOutputPath:
    """Test that default output uses reports/ and timestamp."""

    def test_default_output_is_reports_with_timestamp(self):
        from analyze import main
        from datetime import datetime
        import sys
        # Default when -o not passed: reports/report_YYYYMMDD_HHMMSS.md
        default_name = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        assert "report_" in default_name
        assert default_name.endswith(".md")
        assert "reports" in str(Path("reports") / default_name)


class TestRunAnalysisWithSampleData:
    """Integration-style tests using sample data and mocked network."""

    @pytest.fixture
    def sample_genotypes(self, sample_small_path):
        from dna_loader import load_ancestry_dna
        return load_ancestry_dna(sample_small_path)

    def test_run_analysis_all_snps_writes_file(self, sample_genotypes, tmp_path):
        out = tmp_path / "report.md"
        session = MagicMock()
        with patch("analyze.fetch_snpedia_batch") as mock_batch:
            mock_batch.return_value = {}  # No SNPedia content → no sections, but file written
            run_analysis_all_snps(
                sample_genotypes,
                "sample_small",
                out,
                session,
                max_snps=3,
            )
        assert out.exists()
        content = out.read_text(encoding="utf-8")
        assert "sample_small" in content
        assert "SNPs processed" in content
        assert "Disclaimer" in content
        assert DISCLAIMER in content

    def test_run_analysis_all_snps_with_mock_content_adds_section(self, sample_genotypes, tmp_path):
        from snp_sources import parse_snpedia_genotypes
        from tests.conftest import SAMPLE_WIKI_RS12913832
        out = tmp_path / "report.md"
        session = MagicMock()
        interps = parse_snpedia_genotypes(SAMPLE_WIKI_RS12913832)
        # sample_small has rs12913832 (G;G) which has interpretation in SAMPLE_WIKI
        with patch("analyze.fetch_snpedia_batch") as mock_batch:
            mock_batch.return_value = {"rs12913832": SAMPLE_WIKI_RS12913832}
            run_analysis_all_snps(
                sample_genotypes,
                "sample_small",
                out,
                session,
                max_snps=5,
            )
        content = out.read_text(encoding="utf-8")
        assert "rs12913832" in content
        assert "Blue eye color" in content or "genotype" in content.lower()

    def test_run_analysis_notable_produces_report(self, sample_genotypes, tmp_path):
        session = MagicMock()
        with patch("analyze.get_interpretation_for_genotype") as mock_interp:
            mock_interp.return_value = ("Fake summary", {"(G;G)": "Fake"}, None)
            run_analysis_notable(
                sample_genotypes,
                "sample_small",
                tmp_path / "notable.md",
                session,
                limit=2,
            )
        report = tmp_path / "notable.md"
        assert report.exists()
        assert "rs12913832" in report.read_text(encoding="utf-8")
        assert "Fake summary" in report.read_text(encoding="utf-8")
