"""
Tests for dna_loader: load_ancestry_dna, genotype_str, iter_data_folder.
"""

import pytest
from pathlib import Path

from dna_loader import load_ancestry_dna, genotype_str, iter_data_folder


class TestLoadAncestryDna:
    """Tests for load_ancestry_dna()."""

    def test_loads_valid_file(self, sample_small_path):
        g = load_ancestry_dna(sample_small_path)
        assert len(g) == 5
        assert "rs12913832" in g
        assert g["rs12913832"] == ("G", "G")
        assert g["rs4988235"] == ("A", "G")  # normalized order
        assert g["rs3131972"] == ("A", "G")

    def test_normalizes_genotype_order(self, sample_small_path):
        g = load_ancestry_dna(sample_small_path)
        # allele1, allele2 (G,A) should be stored as (A,G)
        assert g["rs4988235"] == ("A", "G")

    def test_skips_header_and_comments(self, sample_small_path):
        g = load_ancestry_dna(sample_small_path)
        assert "rsid" not in g
        assert "chromosome" not in g

    def test_skips_no_calls(self, tmp_path):
        f = tmp_path / "no_call.txt"
        f.write_text("rsid\tchromosome\tposition\tallele1\tallele2\nrs1\t1\t100\t0\t0\n")
        g = load_ancestry_dna(f)
        assert g == {}

    def test_skips_non_rsid_lines(self, tmp_path):
        f = tmp_path / "bad.txt"
        f.write_text("rsid\tchromosome\tposition\tallele1\tallele2\nfoo\t1\t100\tA\tG\n")
        g = load_ancestry_dna(f)
        assert g == {}

    def test_accepts_path_object_or_string(self, sample_small_path):
        g1 = load_ancestry_dna(sample_small_path)
        g2 = load_ancestry_dna(str(sample_small_path))
        assert g1 == g2

    def test_empty_file_returns_empty_dict(self, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("# only comments\n")
        g = load_ancestry_dna(f)
        assert g == {}

    def test_baseline_and_current_samples(self, sample_baseline_path, sample_current_path):
        base = load_ancestry_dna(sample_baseline_path)
        curr = load_ancestry_dna(sample_current_path)
        assert set(base) == {"rs100", "rs200", "rs300"}
        assert set(curr) == {"rs100", "rs200", "rs300", "rs400"}
        assert set(curr) - set(base) == {"rs400"}
        assert curr["rs400"] == ("T", "T")


class TestGenotypeStr:
    """Tests for genotype_str()."""

    def test_formats_alleles(self):
        assert genotype_str(("A", "G")) == "(A;G)"
        assert genotype_str(("G", "G")) == "(G;G)"

    def test_order_preserved(self):
        assert genotype_str(("G", "A")) == "(G;A)"


class TestIterDataFolder:
    """Tests for iter_data_folder()."""

    def test_yields_file_and_genotypes(self, sample_data_dir):
        items = list(iter_data_folder(sample_data_dir))
        assert len(items) >= 3  # sample_small, sample_baseline, sample_current
        for path, genotypes in items:
            assert path.suffix == ".txt"
            assert isinstance(genotypes, dict)

    def test_nonexistent_dir_yields_nothing(self, tmp_path):
        missing = tmp_path / "nonexistent"
        assert not missing.exists()
        items = list(iter_data_folder(missing))
        assert items == []
