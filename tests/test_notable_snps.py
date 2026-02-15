"""
Tests for notable_snps: NOTABLE_SNPS, get_notable_rsids.
"""

import pytest

from notable_snps import NOTABLE_SNPS, get_notable_rsids


class TestNotableSnps:
    """Tests for NOTABLE_SNPS dict and get_notable_rsids()."""

    def test_notable_snps_nonempty(self):
        assert len(NOTABLE_SNPS) >= 15

    def test_all_keys_are_rsids(self):
        for rsid in NOTABLE_SNPS:
            assert rsid.startswith("rs"), f"Expected rs-prefix: {rsid}"
            assert rsid[2:].isdigit(), f"Expected numeric part: {rsid}"

    def test_all_values_are_nonempty_strings(self):
        for rsid, desc in NOTABLE_SNPS.items():
            assert isinstance(desc, str), rsid
            assert len(desc) > 0, rsid

    def test_known_entries_present(self):
        assert "rs12913832" in NOTABLE_SNPS
        assert "rs4988235" in NOTABLE_SNPS
        assert "rs429358" in NOTABLE_SNPS

    def test_get_notable_rsids_returns_list(self):
        rsids = get_notable_rsids()
        assert isinstance(rsids, list)

    def test_get_notable_rsids_matches_dict_keys(self):
        rsids = get_notable_rsids()
        assert set(rsids) == set(NOTABLE_SNPS.keys())
        assert len(rsids) == len(NOTABLE_SNPS)
