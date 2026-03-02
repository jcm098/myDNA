#!/usr/bin/env python3
"""
Secondary (deeper) analysis of a DNA report: rule-based summary and optional LLM narrative.
Run on a report produced by analyze.py.

Usage:
  python deep_analyze.py report.md [--llm openai|xai] [--api-key KEY] [--output report_deep.md]
"""

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from report_parser import parse_report

# Keywords for rule-based "notable" interpretations (risk, drug, etc.)
RISK_KEYWORDS = re.compile(
    r"\b(risk|mortality|increased|decreased|susceptib|associated with|odds ratio|hazard ratio|CI:)\b",
    re.IGNORECASE,
)
DRUG_KEYWORDS = re.compile(
    r"\b(drug|treatment|therapy|medication|dose|paclitaxel|warfarin|clopidogrel)\b",
    re.IGNORECASE,
)


def run_rule_based_analysis(parsed: Dict) -> List[str]:
    """Produce a rule-based deeper summary from parsed report."""
    lines: List[str] = []
    sections = parsed.get("sections", [])
    meta = parsed.get("meta", {})

    lines.append("## Deeper analysis (rule-based)")
    lines.append("")
    lines.append(f"**Report:** {meta.get('sample', '—')} · **SNPs with interpretations:** {len(sections)}")
    lines.append("")

    # By category (notable SNPs only)
    by_category: Dict[str, List[Dict]] = {}
    uncategorized = []
    for s in sections:
        cat = s.get("category") or "Other"
        if cat == "Other":
            uncategorized.append(s)
        else:
            by_category.setdefault(cat, []).append(s)
    if by_category:
        lines.append("### By topic (curated SNPs)")
        lines.append("")
        for cat in sorted(by_category.keys()):
            items = by_category[cat]
            lines.append(f"- **{cat}:** {len(items)} SNP(s)")
            for it in items[:5]:
                lines.append(f"  - {it['rsid']} {it['genotype']}: {_snippet(it.get('interpretation') or '', 80)}")
            if len(items) > 5:
                lines.append(f"  - … and {len(items) - 5} more")
            lines.append("")
        lines.append("")

    # Interpretations mentioning risk/mortality
    risk_sections = [s for s in sections if s.get("interpretation") and RISK_KEYWORDS.search(s["interpretation"])]
    if risk_sections:
        lines.append("### Interpretations mentioning risk / association")
        lines.append("")
        for s in risk_sections[:15]:
            lines.append(f"- **{s['rsid']}** ({s['genotype']}): {_snippet(s['interpretation'], 120)}")
        if len(risk_sections) > 15:
            lines.append(f"- … and {len(risk_sections) - 15} more")
        lines.append("")

    # Drug/treatment mentions
    drug_sections = [s for s in sections if s.get("interpretation") and DRUG_KEYWORDS.search(s["interpretation"])]
    if drug_sections:
        lines.append("### Drug / treatment relevance")
        lines.append("")
        for s in drug_sections[:10]:
            lines.append(f"- **{s['rsid']}**: {_snippet(s['interpretation'], 100)}")
        if len(drug_sections) > 10:
            lines.append(f"- … and {len(drug_sections) - 10} more")
        lines.append("")

    lines.append("---")
    lines.append("")
    return lines


def _snippet(text: str, max_len: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rsplit(" ", 1)[0] + "…"


# LLM provider config: (base_url, model). None base_url = OpenAI default.
_LLM_CONFIG = {
    "openai": (None, "gpt-4o-mini"),
    "xai": ("https://api.x.ai/v1", "grok-3-mini"),
}


def run_llm_analysis(
    parsed: Dict,
    provider: str = "openai",
    api_key: Optional[str] = None,
) -> Optional[str]:
    """
    Call LLM to produce a short narrative summary of the report.
    Returns markdown string or None if unavailable/failed.
    provider: "openai" or "xai". api_key: use --api-key or OPENAI_API_KEY / XAI_API_KEY.
    """
    if provider not in _LLM_CONFIG:
        return None
    try:
        import openai
    except ImportError:
        print("Install openai: pip install openai", file=sys.stderr)
        return None
    env_key = "XAI_API_KEY" if provider == "xai" else "OPENAI_API_KEY"
    api_key = api_key or os.environ.get(env_key)
    if not api_key:
        print(f"Provide --api-key or set {env_key} to use LLM analysis.", file=sys.stderr)
        return None

    base_url, model = _LLM_CONFIG[provider]
    kwargs = {"api_key": api_key}
    if base_url:
        kwargs["base_url"] = base_url

    sections = parsed.get("sections", [])
    parts = [f"Sample: {parsed.get('meta', {}).get('sample', '—')}", f"SNPs with interpretations: {len(sections)}", ""]
    for s in sections[:50]:
        interp = (s.get("interpretation") or "")[:300]
        parts.append(f"[{s['rsid']} {s.get('genotype', '')}] {s.get('description', '')}: {interp}")
    report_text = "\n".join(parts)
    if len(report_text) > 12000:
        report_text = report_text[:12000] + "\n… [truncated]"

    prompt = """You are summarizing a DNA analysis report (from SNPedia/NCBI) for the report owner. The report is for genealogical and educational use only, not medical advice.

Write a short "Deeper analysis (LLM summary)" section in markdown that:
1. Summarizes 3–5 main themes or notable findings from the genotypes and interpretations.
2. Notes any repeated themes (e.g. drug response, cardiovascular, cancer association) without giving medical advice.
3. Reminds the reader that this is not medical or diagnostic advice and that a healthcare provider should be consulted for health decisions.
Keep the tone neutral and informative. Use bullet points. Do not make up specific numbers or studies not present in the report.

Report excerpt:
"""
    try:
        client = openai.OpenAI(**kwargs)
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You write concise markdown summaries of DNA reports."},
                {"role": "user", "content": prompt + report_text},
            ],
            max_tokens=800,
        )
        content = resp.choices[0].message.content if resp.choices else None
        if content:
            return "\n## Deeper analysis (LLM summary)\n\n" + content.strip() + "\n\n---\n\n"
    except Exception as e:
        # Catch all (APIError, APIConnectionError, etc.) so CLI continues without crashing
        print(f"LLM request failed: {e}", file=sys.stderr)
    return None


def main() -> None:
    p = argparse.ArgumentParser(
        description="Run deeper analysis on a DNA report (rule-based + optional LLM).",
    )
    p.add_argument(
        "report",
        type=Path,
        help="Path to the report markdown file (from analyze.py)",
    )
    p.add_argument(
        "--llm",
        choices=["openai", "xai"],
        default=None,
        help="Use LLM for a narrative summary: openai (GPT) or xai (Grok)",
    )
    p.add_argument(
        "--api-key",
        default=None,
        metavar="KEY",
        help="API key for the chosen --llm (or set OPENAI_API_KEY / XAI_API_KEY)",
    )
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Output path. Default: <report_stem>_deep.md next to the report.",
    )
    args = p.parse_args()

    report_path = Path(args.report)
    if not report_path.exists():
        print(f"Report not found: {report_path}", file=sys.stderr)
        sys.exit(1)

    parsed = parse_report(report_path)
    if not parsed.get("sections"):
        print("No SNP sections found in the report.", file=sys.stderr)
        sys.exit(1)

    out_path = args.output
    if out_path is None:
        out_path = report_path.parent / f"{report_path.stem}_deep.md"

    # Build output: analysis first, then full report, then disclaimer
    original_text = report_path.read_text(encoding="utf-8", errors="replace")
    if "## Disclaimer" in original_text:
        original_text = original_text.split("## Disclaimer")[0].rstrip()
    parts = []
    parts.append("\n".join(run_rule_based_analysis(parsed)))
    llm_block = (
        run_llm_analysis(parsed, args.llm, api_key=args.api_key) if args.llm else None
    )
    if llm_block:
        parts.append(llm_block)
    parts.append("")
    parts.append("---")
    parts.append("")
    parts.append("## Full report")
    parts.append("")
    parts.append(original_text)
    parts.append("")
    if parsed.get("disclaimer"):
        parts.append("## Disclaimer\n")
        parts.append(parsed["disclaimer"])
        parts.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(parts), encoding="utf-8")
    print(f"Wrote deeper analysis to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
