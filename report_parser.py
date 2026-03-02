"""
Parse DNA analysis report (markdown) into structured data for secondary analysis.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Union

from notable_snps import NOTABLE_SNPS


def parse_report(path: Union[str, Path]) -> Dict:
    """
    Parse a DNA report markdown file.
    Returns dict with:
      - header: str (first line / title)
      - meta: dict (sample, total SNPs if present)
      - sections: list of dicts with rsid, description, genotype, interpretation, other_genotypes
      - disclaimer: str or None
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    header = lines[0] if lines else ""
    meta = _extract_meta(lines)
    sections = _extract_sections(lines)
    disclaimer = _extract_disclaimer(lines)
    return {
        "header": header,
        "meta": meta,
        "sections": sections,
        "disclaimer": disclaimer,
    }


def _extract_meta(lines: List[str]) -> Dict[str, str]:
    meta = {}
    for line in lines:
        line = line.strip()
        if line.startswith("**Sample:**"):
            meta["sample"] = line.replace("**Sample:**", "").strip()
        elif "Total SNPs" in line or "SNPs processed" in line:
            # "**Total SNPs in file:** 672,412" or "**SNPs processed:** 3"
            m = re.search(r"(\d[\d,]*)", line)
            if m:
                meta["snps_count"] = m.group(1)
    return meta


def _extract_sections(lines: List[str]) -> List[Dict]:
    sections = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^##\s+(rs\d+)\s*[—\-]\s*(.+)$", line.strip())
        if m:
            rsid = m.group(1)
            description = m.group(2).strip()
            genotype = None
            interpretation = None
            other_genotypes = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("##") and lines[i].strip() != "---":
                line = lines[i].strip()
                if line.startswith("- **Your genotype:**"):
                    genotype = line.replace("- **Your genotype:**", "").strip()
                elif line.startswith("- **Interpretation:**"):
                    interpretation = line.replace("- **Interpretation:**", "").strip()
                elif line.startswith("- ") and ":" in line and not line.startswith("- **"):
                    other_genotypes.append(line)
                i += 1
            sections.append({
                "rsid": rsid,
                "description": description,
                "genotype": genotype,
                "interpretation": interpretation,
                "other_genotypes": other_genotypes,
                "category": NOTABLE_SNPS.get(rsid),
            })
            continue
        i += 1
    return sections


def _extract_disclaimer(lines: List[str]) -> Optional[str]:
    in_disclaimer = False
    buf = []
    for line in lines:
        if "## Disclaimer" in line:
            in_disclaimer = True
            continue
        if in_disclaimer:
            if line.strip() and not line.startswith("##"):
                buf.append(line)
            elif line.strip().startswith("##"):
                break
    return "\n".join(buf).strip() if buf else None
