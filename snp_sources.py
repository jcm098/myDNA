"""
Fetch SNP interpretations from online sources: SNPedia (MediaWiki API) and NCBI.
Rate-limited and cache-friendly for batch analysis.
"""

import re
import time
from typing import Any, Dict, List, Optional, Tuple

import requests

SNPEDIA_API = "https://bots.snpedia.com/api.php"
NCBI_SNP_API = "https://clinicaltables.nlm.nih.gov/api/snps/v3/search"
REQUEST_DELAY_SEC = 1.5  # Be respectful to SNPedia
BATCH_SIZE = 50  # MediaWiki API limit for titles per request

# Security: only allow standard rsid format (rs + digits) before API calls
_RSID_RE = re.compile(r"^rs\d+$")

# Precompiled regexes for parsing (used in hot path)
_RE_GENOTYPE = re.compile(r"\(([ACGT]);([ACGT])\)", re.IGNORECASE)
_RE_WIKI_LINK = re.compile(r"\[\[([^\]|]+\|)?([^\]]+)\]\]")
_RE_WIKI_EXT_LINK = re.compile(r"\[https?://[^\s\]]+\s([^\]]+)\]")
_RE_WIKI_BOLD = re.compile(r"[']{2,}")
_RE_GENO_TEMPLATE = re.compile(r"^\|\s*geno\d+=")
_RE_NUMERIC_CELL = re.compile(r"^[\d.]+\s*$")


def _snpid_to_title(rsid: str) -> str:
    """Convert rs12345 to SNPedia page title Rs12345."""
    if rsid.startswith("rs"):
        return "Rs" + rsid[2:]
    return "Rs" + rsid


def fetch_snpedia_page(rsid: str, session: Optional[requests.Session] = None) -> Optional[str]:
    """
    Fetch raw wiki text for a single SNP from SNPedia MediaWiki API.
    Returns page content or None if not found / error / invalid rsid.
    """
    if not _RSID_RE.match(rsid):
        return None
    sess = session or requests.Session()
    title = _snpid_to_title(rsid)
    params = {
        "format": "json",
        "action": "query",
        "prop": "revisions",
        "rvprop": "content",
        "titles": title,
        "rvslots": "main",
    }
    try:
        r = sess.get(SNPEDIA_API, params=params, timeout=15)
        r.raise_for_status()
        data = r.json()
        pages = data.get("query", {}).get("pages", {})
        page = next(iter(pages.values()), None)
        if not page or page.get("missing"):
            return None
        revs = page.get("revisions", [])
        if not revs:
            return None
        slot = revs[0].get("slots", {}).get("main", {})
        return slot.get("*") or revs[0].get("*") or ""
    except Exception:
        return None


def fetch_snpedia_batch(
    rsids: List[str],
    session: Optional[requests.Session] = None,
) -> Dict[str, Optional[str]]:
    """
    Fetch raw wiki text for multiple SNPs in one API call (up to BATCH_SIZE).
    Returns dict: rsid -> wiki_content or None if missing/error.
    Invalid rsids are skipped (not sent to the API).
    """
    valid_rsids = [r for r in rsids if _RSID_RE.match(r)]
    if not valid_rsids:
        return {r: None for r in rsids}
    sess = session or requests.Session()
    titles = "|".join(_snpid_to_title(rsid) for rsid in valid_rsids)
    params = {
        "format": "json",
        "action": "query",
        "prop": "revisions",
        "rvprop": "content",
        "titles": titles,
        "rvslots": "main",
    }
    result: Dict[str, Optional[str]] = {rsid: None for rsid in rsids}
    try:
        r = sess.get(SNPEDIA_API, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()
        pages = data.get("query", {}).get("pages", {})
        # Map title back to rsid (SNPedia uses Rs12345)
        title_to_rsid = {_snpid_to_title(rsid): rsid for rsid in valid_rsids}
        for page in pages.values():
            if page.get("missing"):
                continue
            title = page.get("title", "")
            rsid = title_to_rsid.get(title)
            if not rsid:
                continue
            revs = page.get("revisions", [])
            if not revs:
                continue
            slot = revs[0].get("slots", {}).get("main", {})
            content = slot.get("*") or revs[0].get("*") or ""
            result[rsid] = content
    except Exception:
        pass
    return result


def _clean_wiki(s: str) -> str:
    """Strip wiki markup for display."""
    s = _RE_WIKI_LINK.sub(r"\2", s)
    s = _RE_WIKI_EXT_LINK.sub(r"\1", s)
    s = _RE_WIKI_BOLD.sub("", s)
    return s.strip()


def parse_snpedia_genotypes(wiki_text: str) -> Dict[str, str]:
    """
    Parse SNPedia wiki text for genotype -> interpretation.
    Handles table rows like | (A;G) || magnitude || repute || summary
    and inline * (A;G) ... or '''(A;G)''' ...
    """
    if not wiki_text:
        return {}
    result: Dict[str, str] = {}
    for line in wiki_text.splitlines():
        g = _RE_GENOTYPE.search(line)
        if not g:
            continue
        a, b = g.group(1).upper(), g.group(2).upper()
        key = f"({a};{b})" if a <= b else f"({b};{a})"
        cells = [c.strip() for c in re.split(r"\|\|", line)]
        summary = ""
        for cell in reversed(cells):
            cell = _clean_wiki(cell)
            if cell and cell != key and not _RE_NUMERIC_CELL.match(cell):
                summary = cell
                break
        if not summary:
            after = line[g.end() :].strip()
            summary = _clean_wiki(re.sub(r"^[\|\s]+", "", after))
        if summary and _RE_GENO_TEMPLATE.match(summary):
            summary = ""
        if summary and len(summary) > 15 and (key not in result or len(summary) > len(result.get(key, ""))):
            result[key] = summary[:600]
    return result


def fetch_ncbi_snp(rsid: str, session: Optional[requests.Session] = None) -> Optional[Dict[str, Any]]:
    """
    Fetch SNP metadata from NCBI Clinical Tables API (dbSNP).
    Returns dict with gene, chromosome, position, etc., or None.
    """
    if not _RSID_RE.match(rsid):
        return None
    sess = session or requests.Session()
    try:
        r = sess.get(
            NCBI_SNP_API,
            params={"terms": rsid, "maxList": 5},
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()
        # Response format: [ total_count, [ [id, fields...], ... ] ]
        if not isinstance(data, list) or len(data) < 2:
            return None
        rows = data[1]
        if not rows:
            return None
        # First row is the SNP; structure may vary
        return {"raw": rows[0] if isinstance(rows[0], list) else rows, "rsid": rsid}
    except Exception:
        return None


def get_interpretation_for_genotype(
    rsid: str,
    genotype: Tuple[str, str],
    session: Optional[requests.Session] = None,
    use_cache: Optional[Dict[str, str]] = None,
) -> Tuple[Optional[str], Dict[str, str], Optional[Dict[str, Any]]]:
    """
    Get SNPedia interpretation for this genotype.
    Returns (summary_for_this_genotype, all_genotypes_interpretations, ncbi_info).
    use_cache: optional dict rsid -> raw wiki text to avoid refetching.
    """
    if not _RSID_RE.match(rsid):
        return None, {}, None
    cache = use_cache or {}
    if rsid in cache:
        wiki_text = cache[rsid]
    else:
        wiki_text = fetch_snpedia_page(rsid, session)
        if use_cache is not None:
            use_cache[rsid] = wiki_text or ""
        time.sleep(REQUEST_DELAY_SEC)
    interpretations = parse_snpedia_genotypes(wiki_text or "")
    gt_str = f"({genotype[0]};{genotype[1]})"
    summary = interpretations.get(gt_str)
    ncbi = fetch_ncbi_snp(rsid, session)
    time.sleep(0.5)
    return summary, interpretations, ncbi
