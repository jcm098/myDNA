"""
Curated list of notable SNPs commonly interpreted for traits, health, and ancestry.
Used to prioritize which SNPs to look up from online sources.
Sources: SNPedia, published literature (see README).
"""

from typing import Dict, List

# rsid -> short description (for report sections)
NOTABLE_SNPS: Dict[str, str] = {
    # Traits & appearance
    "rs12913832": "Eye color (blue)",
    "rs1805007": "Red hair / skin / anesthesia",
    "rs6152": "Male pattern baldness",
    "rs4988235": "Lactose tolerance",
    # Behavior & metabolism
    "rs53576": "Oxytocin receptor / social behavior",
    "rs9939609": "Obesity / type-2 diabetes (FTO)",
    "rs7903146": "Type-2 diabetes (TCF7L2)",
    # Cardiovascular & lipids
    "rs429358": "ApoE / Alzheimer's (Cys/Arg)",
    "rs7412": "ApoE / Alzheimer's (Cys/Arg)",
    # Fitness & physiology
    "rs1815739": "Muscle performance (ACTN3)",
    "rs333": "HIV resistance (CCR5)",
    # Caffeine
    "rs762551": "Caffeine metabolism (CYP1A2)",
    # Alcohol
    "rs671": "Alcohol flush (ALDH2)",
    # Additional well-known
    "rs4680": "COMT / stress / pain",
    "rs1801133": "MTHFR / folate",
    "rs1801131": "MTHFR / folate",
    "rs1799971": "Opioid receptor (OPRM1)",
    "rs12722495": "Celiac disease (IL2/IL21)",
    "rs2187668": "Celiac disease (HLA-DQ)",
}


def get_notable_rsids() -> List[str]:
    """Return list of notable rsids."""
    return list(NOTABLE_SNPS.keys())
