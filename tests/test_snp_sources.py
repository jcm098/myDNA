"""
Tests for snp_sources: _snpid_to_title, parse_snpedia_genotypes, _clean_wiki, fetch_snpedia_batch (mocked).
No network required for parsing tests; batch fetch tested with mock.
"""

import pytest
from unittest.mock import patch, MagicMock

from snp_sources import (
    _snpid_to_title,
    parse_snpedia_genotypes,
    fetch_snpedia_batch,
    fetch_snpedia_page,
    get_interpretation_for_genotype,
    BATCH_SIZE,
)
from tests.conftest import SAMPLE_WIKI_RS12913832, SAMPLE_WIKI_WITH_LINKS


class TestSnpidToTitle:
    """Tests for _snpid_to_title()."""

    def test_rs_prefix_converted(self):
        assert _snpid_to_title("rs12913832") == "Rs12913832"
        assert _snpid_to_title("rs1") == "Rs1"

    def test_without_rs_prefix(self):
        assert _snpid_to_title("12913832") == "Rs12913832"


class TestInvalidRsidRejected:
    """Security: invalid rsid format is rejected before any API call."""

    def test_fetch_snpedia_page_rejects_invalid_rsid(self):
        # Non-digit suffix or path-like input should return None without hitting API
        assert fetch_snpedia_page("rs12ab") is None
        assert fetch_snpedia_page("rs") is None
        assert fetch_snpedia_page("../../../etc/passwd") is None

    @patch("snp_sources.requests.Session")
    def test_fetch_snpedia_batch_skips_invalid_rsids(self, mock_session_class):
        mock_get = MagicMock()
        mock_session_class.return_value.get = mock_get
        mock_get.return_value.json.return_value = {"query": {"pages": {}}}
        mock_get.return_value.raise_for_status = MagicMock()
        result = fetch_snpedia_batch(["rs12ab", "invalid", "rs1"])
        # Invalid rsids get None; valid rs1 was sent to API (empty response)
        assert result["rs12ab"] is None
        assert result["invalid"] is None
        assert "rs1" in result

    def test_get_interpretation_for_genotype_returns_empty_for_invalid_rsid(self):
        summary, interps, ncbi = get_interpretation_for_genotype("rs12ab", ("A", "G"))
        assert summary is None
        assert interps == {}
        assert ncbi is None


class TestParseSnpediaGenotypes:
    """Tests for parse_snpedia_genotypes() with sample wiki text (no network)."""

    def test_parses_table_genotypes(self):
        interps = parse_snpedia_genotypes(SAMPLE_WIKI_RS12913832)
        assert "(G;G)" in interps
        assert "Blue eye color" in interps["(G;G)"]
        assert "(A;G)" in interps
        assert "(A;A)" in interps

    def test_normalizes_allele_order(self):
        interps = parse_snpedia_genotypes(SAMPLE_WIKI_RS12913832)
        # (G;A) should be stored as (A;G) for consistency
        assert "(A;G)" in interps

    def test_empty_input_returns_empty(self):
        assert parse_snpedia_genotypes("") == {}
        assert parse_snpedia_genotypes(None) == {}

    def test_strips_wiki_links(self):
        interps = parse_snpedia_genotypes(SAMPLE_WIKI_WITH_LINKS)
        # Should not contain [[ or ]] in the summary text
        for v in interps.values():
            assert "[[" not in v
            assert "]]" not in v

    def test_skips_short_or_template_summaries(self):
        wiki = "| (A;A) || | geno1=(A;A) |\n"
        interps = parse_snpedia_genotypes(wiki)
        # geno1= template should be skipped
        assert interps.get("(A;A)") != "| geno1=(A;A)"


class TestFetchSnpediaBatch:
    """Tests for fetch_snpedia_batch() with mocked requests."""

    def test_empty_rsids_returns_empty(self):
        assert fetch_snpedia_batch([]) == {}

    @patch("snp_sources.requests.Session")
    def test_batch_returns_content_for_each_rsid(self, mock_session_class):
        mock_get = MagicMock()
        mock_session_class.return_value.get = mock_get
        # MediaWiki API response shape
        mock_get.return_value.json.return_value = {
            "query": {
                "pages": {
                    "-1": {"title": "Rs12913832", "revisions": [{"slots": {"main": {"*": "test content"}}}]},
                }
            }
        }
        mock_get.return_value.raise_for_status = MagicMock()
        result = fetch_snpedia_batch(["rs12913832"])
        assert "rs12913832" in result
        assert result["rs12913832"] == "test content"

    @patch("snp_sources.requests.Session")
    def test_missing_page_returns_none_for_that_rsid(self, mock_session_class):
        mock_get = MagicMock()
        mock_session_class.return_value.get = mock_get
        mock_get.return_value.json.return_value = {
            "query": {
                "pages": {
                    "123": {"title": "Rs99999", "missing": True},
                }
            }
        }
        mock_get.return_value.raise_for_status = MagicMock()
        result = fetch_snpedia_batch(["rs99999"])
        assert result.get("rs99999") is None
