#!/usr/bin/env python3
"""
Detailed DNA analysis using data from the data/ folder and interpretations
from online sources (SNPedia, NCBI). Generates a markdown report.

Usage:
  python analyze.py [--all] [--data-dir DATA] [--output REPORT.md] [--limit N]
  Use --all to run across every SNP in your file (batch lookups; report includes only SNPs with SNPedia interpretations).
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from dna_loader import load_ancestry_dna, genotype_str
from notable_snps import NOTABLE_SNPS, get_notable_rsids
from snp_sources import (
    BATCH_SIZE,
    REQUEST_DELAY_SEC,
    fetch_snpedia_batch,
    get_interpretation_for_genotype,
    parse_snpedia_genotypes,
)
import requests


def run_analysis_all_snps(
    genotypes: Dict[str, Tuple[str, str]],
    sample_name: str,
    output_path: Path,
    session: requests.Session,
    max_snps: Optional[int] = None,
    report_title: Optional[str] = None,
    report_subtitle: Optional[str] = None,
) -> None:
    """Run analysis across SNPs: batch-fetch SNPedia, report only those with interpretations."""
    rsids = list(genotypes.keys())
    if max_snps is not None:
        rsids = rsids[:max_snps]
    total = len(rsids)
    lines: List[str] = []
    lines.append(report_title or "# DNA Analysis Report (All SNPs)")
    lines.append("")
    lines.append(f"**Sample:** {sample_name}")
    lines.append(f"**SNPs processed:** {total:,}")
    if report_subtitle:
        lines.append("")
        lines.append(report_subtitle)
    lines.append("")
    lines.append(
        "Interpretations from **SNPedia** (batch lookups). "
        "Only SNPs with a SNPedia page and an interpretation for your genotype are listed."
    )
    lines.append("")
    lines.append("---")
    lines.append("")

    reported = 0
    batch_num = 0
    num_batches = (total + BATCH_SIZE - 1) // BATCH_SIZE
    for i in range(0, total, BATCH_SIZE):
        batch = rsids[i : i + BATCH_SIZE]
        batch_num += 1
        print(f"Batch {batch_num}/{num_batches} ({len(batch)} SNPs)...", file=sys.stderr)
        batch_content = fetch_snpedia_batch(batch, session=session)
        time.sleep(REQUEST_DELAY_SEC)
        for rsid in batch:
            content = batch_content.get(rsid)
            if not content:
                continue
            gt = genotypes.get(rsid)
            if not gt:
                continue
            interps = parse_snpedia_genotypes(content)
            gt_str = genotype_str(gt)
            summary = interps.get(gt_str)
            if not summary:
                continue
            reported += 1
            desc = NOTABLE_SNPS.get(rsid, "SNP")
            lines.append(f"## {rsid} — {desc}")
            lines.append("")
            lines.append(f"- **Your genotype:** {gt_str}")
            lines.append(f"- **Interpretation:** {summary}")
            if len(interps) > 1:
                lines.append("")
                lines.append("Other genotypes at this SNP:")
                for g, t in sorted(interps.items()):
                    if g != gt_str:
                        lines.append(f"  - {g}: {t[:200]}{'…' if len(t) > 200 else ''}")
            lines.append("")
            lines.append("---")
            lines.append("")

    lines.append("")
    lines.append("## Disclaimer")
    lines.append("")
    lines.append(
        "This report is for **genealogical and educational use only**. It is not intended "
        "for medical, diagnostic, or health purposes. SNP interpretations are from "
        "SNPedia and may be incomplete or outdated. Consult a healthcare provider "
        "for any health-related decisions."
    )
    lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote report to {output_path} ({reported} SNPs with interpretations from {total:,} total).", file=sys.stderr)


def run_analysis_notable(
    data_dir: Path,
    output_path: Path,
    limit: Optional[int] = 20,
    cache_snpedia: Optional[dict] = None,
) -> None:
    """Run analysis on curated notable SNPs only (with optional NCBI lookups)."""
    data_dir = Path(data_dir)
    output_path = Path(output_path)
    notable = get_notable_rsids()
    cache = cache_snpedia if cache_snpedia is not None else {}

    files = list(data_dir.glob("*.txt"))
    if not files:
        print("No .txt files in data directory.", file=sys.stderr)
        sys.exit(1)
    genotypes = load_ancestry_dna(files[0])
    sample_name = files[0].stem

    session = requests.Session()
    session.headers.setdefault("User-Agent", "DNA-Analysis/1.0 (personal research)")

    lines: List[str] = []
    lines.append("# DNA Analysis Report")
    lines.append("")
    lines.append(f"**Sample:** {sample_name}")
    lines.append(f"**Total SNPs in file:** {len(genotypes):,}")
    lines.append("")
    lines.append("Interpretations are from **SNPedia** and **NCBI** (see disclaimer below).")
    lines.append("")
    lines.append("---")
    lines.append("")

    found = 0
    for rsid in notable:
        if limit is not None and found >= limit:
            break
        if rsid not in genotypes:
            continue
        gt = genotypes[rsid]
        desc = NOTABLE_SNPS.get(rsid, "SNP")
        summary, all_interps, ncbi = get_interpretation_for_genotype(
            rsid, gt, session=session, use_cache=cache
        )
        found += 1

        lines.append(f"## {rsid} — {desc}")
        lines.append("")
        lines.append(f"- **Your genotype:** {genotype_str(gt)}")
        if summary:
            lines.append(f"- **Interpretation:** {summary}")
        else:
            lines.append("- **Interpretation:** *(no SNPedia entry for this genotype)*")
        if all_interps:
            lines.append("")
            lines.append("Other genotypes at this SNP:")
            for g, t in sorted(all_interps.items()):
                if g != genotype_str(gt):
                    lines.append(f"  - {g}: {t[:200]}{'…' if len(t) > 200 else ''}")
        if ncbi and isinstance(ncbi.get("raw"), list):
            raw = ncbi["raw"]
            if len(raw) > 1:
                lines.append("")
                lines.append(f"- **NCBI/dbSNP:** gene/position info available (raw id: {raw[0]})")
        lines.append("")
        lines.append("---")
        lines.append("")

    lines.append("")
    lines.append("## Disclaimer")
    lines.append("")
    lines.append(
        "This report is for **genealogical and educational use only**. It is not intended "
        "for medical, diagnostic, or health purposes. SNP interpretations are from "
        "SNPedia and NCBI and may be incomplete or outdated. Consult a healthcare provider "
        "for any health-related decisions."
    )
    lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote report to {output_path} ({found} SNPs analyzed).", file=sys.stderr)


def main() -> None:
    p = argparse.ArgumentParser(
        description="Analyze AncestryDNA data with online SNP lookups (SNPedia)."
    )
    p.add_argument(
        "--all",
        action="store_true",
        help="Run across ALL SNPs in the file (batch lookups; report only SNPs with SNPedia interpretations)",
    )
    p.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "data",
        help="Directory containing AncestryDNA .txt file(s)",
    )
    p.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        metavar="FILE",
        help="Output report path. If not set, writes to reports/report_YYYYMMDD_HHMMSS.md",
    )
    p.add_argument(
        "--limit",
        type=int,
        default=25,
        help="Max number of notable SNPs when not using --all (default 25)",
    )
    p.add_argument(
        "--max-snps",
        type=int,
        default=None,
        help="When using --all, only process first N SNPs (default: all). Use for testing.",
    )
    p.add_argument(
        "--baseline",
        type=Path,
        default=None,
        metavar="FILE",
        help="Older DNA export to compare against; only SNPs that are NEW (in current file but not in baseline) are processed. Use with --all.",
    )
    args = p.parse_args()

    # Default: reports subfolder with timestamped filename
    if args.output is None:
        args.output = (
            Path(__file__).resolve().parent
            / "reports"
            / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        )

    data_dir = Path(args.data_dir).resolve()
    data_dir_files = list(data_dir.glob("*.txt"))
    if not data_dir_files:
        print("No .txt files in data directory.", file=sys.stderr)
        sys.exit(1)

    session = requests.Session()
    session.headers.setdefault("User-Agent", "DNA-Analysis/1.0 (personal research)")

    if args.baseline is not None:
        # New-SNPs-only mode: baseline = older file, current = newer file in data dir
        baseline_path = Path(args.baseline).resolve()
        if not baseline_path.exists():
            print(f"Baseline file not found: {baseline_path}", file=sys.stderr)
            sys.exit(1)
        baseline_genotypes = load_ancestry_dna(baseline_path)
        baseline_rsids = set(baseline_genotypes.keys())
        # Current = file in data_dir with most SNPs (assume newest export has more)
        current_candidates = [
            (f, load_ancestry_dna(f))
            for f in data_dir_files
            if f.resolve() != baseline_path
        ]
        if not current_candidates:
            print(
                "Data directory has only the baseline file. Add a newer export to compare.",
                file=sys.stderr,
            )
            sys.exit(1)
        current_path, current_genotypes = max(
            current_candidates, key=lambda x: len(x[1])
        )
        new_rsids = set(current_genotypes.keys()) - baseline_rsids
        new_genotypes = {r: current_genotypes[r] for r in new_rsids}
        if not new_genotypes:
            print(
                "No new SNPs: current file has no SNPs that are not in the baseline.",
                file=sys.stderr,
            )
            sys.exit(0)
        print(
            f"Baseline: {baseline_path.name} ({len(baseline_rsids):,} SNPs). "
            f"Current: {current_path.name} ({len(current_genotypes):,} SNPs). "
            f"Processing {len(new_genotypes):,} new SNPs only.",
            file=sys.stderr,
        )
        run_analysis_all_snps(
            new_genotypes,
            current_path.stem,
            args.output,
            session,
            max_snps=args.max_snps,
            report_title="# DNA Analysis Report (New SNPs Only)",
            report_subtitle=(
                f"**Baseline:** {baseline_path.name} ({len(baseline_rsids):,} SNPs). "
                f"Only SNPs present in the current export but not in the baseline were analyzed."
            ),
        )
        return

    # Pick current file (single-file mode: use file with most SNPs = newest)
    file_genotypes = [(f, load_ancestry_dna(f)) for f in data_dir_files]
    _current_path, genotypes = max(file_genotypes, key=lambda x: len(x[1]))
    sample_name = _current_path.stem

    if args.all:
        run_analysis_all_snps(
            genotypes, sample_name, args.output, session, max_snps=args.max_snps
        )
    else:
        run_analysis_notable(data_dir, args.output, limit=args.limit, cache_snpedia={})


if __name__ == "__main__":
    main()
