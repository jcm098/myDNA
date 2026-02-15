"""
Load and parse AncestryDNA raw data exports.
Data format: tab-delimited rsid, chromosome, position, allele1, allele2.
"""

from pathlib import Path
from typing import Dict, Iterator, Tuple, Union


def load_ancestry_dna(path: Union[str, Path]) -> Dict[str, Tuple[str, str]]:
    """
    Load an AncestryDNA raw data file.
    Returns dict mapping rsid -> (allele1, allele2). Genotype is normalized
    so alleles are sorted for consistent (A,G) vs (G,A) comparison.
    """
    path = Path(path)
    genotypes: Dict[str, Tuple[str, str]] = {}
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 5:
                continue
            rsid, _chrom, _pos, a1, a2 = parts[0], parts[1], parts[2], parts[3], parts[4]
            if not rsid.startswith("rs") or rsid == "rsid":
                continue
            # Skip no-calls
            if a1 == "0" and a2 == "0":
                continue
            # Normalize genotype order for consistent lookup
            alleles = (a1, a2) if a1 <= a2 else (a2, a1)
            genotypes[rsid] = alleles
    return genotypes


def genotype_str(alleles: Tuple[str, str]) -> str:
    """Format genotype as (A;B) style used by SNPedia."""
    return f"({alleles[0]};{alleles[1]})"


def iter_data_folder(folder: Union[str, Path]) -> Iterator[Tuple[Path, Dict[str, Tuple[str, str]]]]:
    """Yield (file_path, genotypes) for each .txt file in folder."""
    folder = Path(folder)
    if not folder.is_dir():
        return
    for p in folder.glob("*.txt"):
        try:
            yield p, load_ancestry_dna(p)
        except Exception:
            continue
