# DNA Analysis

Analyzes **AncestryDNA raw data** and produces markdown reports using genotype interpretations from **SNPedia** and **NCBI**.

## Requirements

- Python 3.9+
- [requests](https://pypi.org/project/requests/) (`pip install -r requirements.txt`)

## Setup

```bash
git clone https://github.com/jcm098/DNA.git
cd DNA
pip install -r requirements.txt
```

## Data

Place one or more AncestryDNA raw data exports in the `data/` folder:

- **Format:** Tab-delimited `.txt` (rsid, chromosome, position, allele1, allele2)
- **Source:** Ancestry.com → DNA → Settings → Download Raw DNA Data
- **Privacy:** Files in `data/*.txt` are gitignored and never committed

When multiple files are present, the one with the most SNPs is treated as the current (newest) export.

## Usage

### Quick: notable SNPs only (default)

Looks up a curated list of ~20 well-known SNPs (e.g. lactose tolerance, ApoE, MTHFR). Fast; includes NCBI metadata.

```bash
python analyze.py                    # default: 25 SNPs
python analyze.py --limit 15          # fewer SNPs
```

### Full: all SNPs in your file

Batch lookups for every SNP; report lists only those with a SNPedia interpretation for your genotype. Can take hours for large files (rate-limited).

```bash
python analyze.py --all
```

Output defaults to `reports/report_YYYYMMDD_HHMMSS.md` unless you set `-o`.

### New SNPs only (after a newer export)

Process only SNPs that appear in your newer file but not in an older baseline. Use after downloading a new Ancestry export.

```bash
python analyze.py --all --baseline data/AncestryDNA - Jeff - 20160215.txt
```

### Options

| Option | Description |
|--------|-------------|
| `--all` | Process all SNPs (batch mode); report only those with SNPedia interpretations |
| `--baseline FILE` | Compare to older export; process only new SNPs (use with `--all`) |
| `--data-dir DIR` | Directory containing `.txt` exports (default: `data/`) |
| `--output`, `-o FILE` | Report path (default: `reports/report_YYYYMMDD_HHMMSS.md`) |
| `--limit N` | Max notable SNPs when not using `--all` (default: 25) |
| `--max-snps N` | When using `--all`, process only first N SNPs (e.g. for testing) |

## Reports

- **Default path:** `reports/report_YYYYMMDD_HHMMSS.md` (timestamped when no `-o` is given)
- **Custom path:** `python analyze.py -o reports/my_report.md`
- The `reports/` directory is created automatically. Its contents are gitignored.

## Online sources

- **SNPedia** (https://snpedia.com): Genotype interpretations via MediaWiki API at `bots.snpedia.com`. Requests are rate-limited (~1.5 s between batch lookups).
- **NCBI Clinical Tables SNP API**: dbSNP metadata (used in notable-SNP mode only).

## Project layout

```
DNA/
├── analyze.py       # Entry point; CLI and report generation
├── dna_loader.py    # Parse AncestryDNA .txt files
├── notable_snps.py  # Curated SNP list and descriptions
├── snp_sources.py   # SNPedia + NCBI fetch and parsing
├── data/            # Put Ancestry .txt exports here (gitignored)
├── reports/         # Generated reports (gitignored)
├── requirements.txt
└── README.md
```

## Disclaimer

This tool is for **genealogical and educational use only**. It is not intended for medical, diagnostic, or health purposes. SNP interpretations are from SNPedia and NCBI and may be incomplete or outdated. Consult a healthcare provider for any health-related decisions.
