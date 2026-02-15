# DNA Analysis

Analyzes **AncestryDNA raw data** from the `data/` folder and produces a detailed report using interpretations from **online sources** (SNPedia and NCBI).

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Analyze data in ./data and write report.md (default)
python analyze.py

# Default: report saved to reports/report_YYYYMMDD_HHMMSS.md
python analyze.py --all

# Custom path (any location; use reports/ to keep in subfolder)
python analyze.py --data-dir ./data --output reports/my_report.md

# Run across ALL SNPs in your file (batch lookups; report lists only SNPs with SNPedia interpretations)
python analyze.py --all

# Run only on NEW SNPs (vs an older export): process SNPs that appear in the newer file but not in the baseline
python analyze.py --all --baseline data/AncestryDNA - Jeff - 20160215.txt -o report_new_only.md

# Optional: limit how many SNPs to process when using --all (e.g. for testing)
python analyze.py --all --max-snps 500

# Notable SNPs only (faster; default 25)
python analyze.py --limit 15
```

## Data

Place your AncestryDNA raw data export (`.txt`, tab-delimited: rsid, chromosome, position, allele1, allele2) in the `data/` folder.

## Online Sources

- **SNPedia** (https://snpedia.com): genotype interpretations, magnitude, and summaries via the MediaWiki API at `bots.snpedia.com`. Requests are rate-limited (~1.5 s between lookups).
- **NCBI Clinical Tables SNP API**: dbSNP metadata (e.g. gene, position) for context.

## Disclaimer

This tool is for **genealogical and educational use only**. It is not intended for medical, diagnostic, or health purposes. Always consult a healthcare provider for health-related decisions.
