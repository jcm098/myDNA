"""
Pytest fixtures and shared test data.
Sample data is in tests/sample_data/ so tests run without real DNA files or network.
"""

import pytest
from pathlib import Path

# Directory containing this conftest.py
TESTS_DIR = Path(__file__).resolve().parent
SAMPLE_DATA_DIR = TESTS_DIR / "sample_data"


@pytest.fixture
def sample_data_dir():
    """Path to tests/sample_data/."""
    return SAMPLE_DATA_DIR


@pytest.fixture
def sample_small_path(sample_data_dir):
    """Path to sample_small.txt (valid Ancestry format, few SNPs)."""
    return sample_data_dir / "sample_small.txt"


@pytest.fixture
def sample_baseline_path(sample_data_dir):
    """Path to sample_baseline.txt (older export, 3 SNPs)."""
    return sample_data_dir / "sample_baseline.txt"


@pytest.fixture
def sample_current_path(sample_data_dir):
    """Path to sample_current.txt (newer export, 4 SNPs; rs400 is new)."""
    return sample_data_dir / "sample_current.txt"


# Sample SNPedia-style wiki text for parse_snpedia_genotypes (no network)
SAMPLE_WIKI_RS12913832 = """{{rs12913832}}
'''rs12913832''' is a SNP in the [[OCA2]] gene.
{| class="wikitable"
| (G;G) || 3 || Good || Blue eye color is associated with this genotype.
| (A;G) || 2 || || Mixed; reduced OCA2 activity.
| (A;A) || 1 || || Brown eye color typically.
|}"""

SAMPLE_WIKI_WITH_LINKS = """| (A;G) || 2 || [[Some page|Link text]] and [https://example.com label] and '''bold'''.
"""
