"""
Supplier categorization — maps each supplier's parent company to a business
category so the pipeline can tailor data-fetching and risk-weighting strategies
per supplier type.

Categories are based on the actual 91 suppliers in the P&G dataset.
"""

# ── Parent → category mapping ──────────────────────────────────────────────
# Key = parent_name (as it appears in the Excel), Value = category slug

SUPPLIER_CATEGORIES: dict[str, str] = {
    # Security Services
    "Securitas AB": "security_services",
    "SECURITAS FRANCE SARL": "security_services",
    "SECURITAS GmbH B+L": "security_services",
    "FIDUCIAL": "security_services",
    "Hörmann Holding GmbH & Co. KG": "security_services",
    # Note: Hörmann parent renders with special char — also match the raw Excel form
    "H\udcf6rmann Holding GmbH & Co. KG": "security_services",

    # IT / Software / Outsourcing
    "INFOSYS LIMITED": "it_software",
    "ACCENTURE PUBLIC LIMITED COMPANY": "it_software",
    "Microsoft Corporation": "it_software",
    "Dell Technologies Inc.": "it_software",
    "Palantir Technologies Inc.": "it_software",
    "CLOUDINARY LTD": "it_software",
    "CRAZY EGG INC.": "it_software",
    "CLOUDFIDE SP Z O O": "it_software",
    "COSTRATEGIX LTD": "it_software",
    "SONATA SOFTWARE LIMITED": "it_software",
    "CYBER HUNTERS LTD": "it_software",
    "ANEXIA s.r.o.": "it_software",

    # Staffing / HR
    "Adecco Group AG": "staffing_hr",
    "XLC SERVICES OF CINCINNATI, OHIO, INC.": "staffing_hr",

    # Professional Services (audit, consulting, tax)
    "Ernst & Young LLP": "professional_services",
    "BDO INDIA LLP": "professional_services",
    "Ryan, LLC": "professional_services",
    "ECOVADIS": "professional_services",

    # Industrial / Engineering
    "The Boeing Company": "industrial_engineering",
    "Corrosion Probe, Inc.": "industrial_engineering",
    "Xylem Inc.": "industrial_engineering",
    "HPV Engineering,s.r.o.": "industrial_engineering",
    "BETONCONSULT, s.r.o.": "industrial_engineering",
    "DANEKER, spol. s r.o.": "industrial_engineering",
    "GEMA SP Z O O": "industrial_engineering",
    "L D E SP Z O O": "industrial_engineering",
    "IMARK SISTEM SRL": "industrial_engineering",
    "Dover Corporation": "industrial_engineering",

    # Lab / Scientific Equipment
    "Thermo Fisher Scientific Inc.": "lab_scientific",
    "AGILENT TECHNOLOGIES, INC.": "lab_scientific",
    "Carl-Zeiss-Stiftung": "lab_scientific",
    "KEYENCE CORPORATION": "lab_scientific",
    "Medi Kauf Braun GmbH & Co.KG": "lab_scientific",
    "BRADY CORPORATION": "lab_scientific",

    # Facility / Building / Electrical
    "VINCI": "facility_building",
    "RS GROUP PLC": "facility_building",
    "TECHTIM ELECTRIC SRL": "facility_building",

    # Advertising / Media / Digital
    "PUBLICIS GROUPE MEDIA BUCHAREST S.A.": "advertising_media",
    "SPOTIFY TECHNOLOGY S.A.": "advertising_media",
    "TALENT GARDEN SPA": "advertising_media",

    # Energy / Utilities / Telecom
    "NATURGY ENERGY GROUP SA.": "energy_utilities",
    "TELEFONICA, SA": "energy_utilities",

    # Employee Benefits
    "EDENRED": "employee_benefits",
    "EDENRED (UK GROUP) LIMITED": "employee_benefits",

    # Packaging
    "BERGAMI SRL": "packaging",

    # Environmental Services
    "EURO.ECO. SRL": "environmental_services",

    # Training / Consulting
    "Six Seconds": "training_consulting",

    # Instrumentation
    "F.M INSTRUMENTATION": "instrumentation",

    # Other
    "HLV LIMITED": "other",
}


# ── Category-specific risk keywords for GNews queries ──────────────────────
# These augment the base supplier name query to find category-relevant articles.

CATEGORY_RISK_KEYWORDS: dict[str, list[str]] = {
    "security_services": [
        "security breach", "guard incident", "licensing violation",
        "labor dispute", "strike", "contract loss", "negligence",
    ],
    "it_software": [
        "data breach", "outage", "cyber attack", "layoff", "acquisition",
        "vulnerability", "service disruption", "downtime", "CVE",
        "zero-day", "patch", "exploit", "CISA advisory",
    ],
    "staffing_hr": [
        "labor violation", "wage theft", "discrimination lawsuit",
        "worker safety", "regulatory fine", "staffing shortage",
    ],
    "professional_services": [
        "audit failure", "investigation", "fraud", "regulatory fine",
        "conflict of interest", "malpractice", "SEC inquiry",
    ],
    "industrial_engineering": [
        "product recall", "factory shutdown", "safety incident",
        "production delay", "supply shortage", "quality defect",
    ],
    "lab_scientific": [
        "FDA warning", "product recall", "contamination", "calibration failure",
        "supply shortage", "regulatory action", "clinical trial",
    ],
    "facility_building": [
        "construction delay", "safety violation", "accident",
        "permit revoked", "structural failure", "contract dispute",
    ],
    "advertising_media": [
        "brand controversy", "boycott", "misinformation", "data privacy",
        "content moderation", "advertiser pullout", "FTC inquiry",
    ],
    "energy_utilities": [
        "oil spill", "pipeline leak", "sanctions", "tariff",
        "regulatory fine", "environmental violation", "blackout",
    ],
    "employee_benefits": [
        "payment processing failure", "fraud", "data breach",
        "regulatory change", "service disruption",
    ],
    "packaging": [
        "supply shortage", "raw material price", "quality defect",
        "environmental regulation", "recycling mandate",
    ],
    "environmental_services": [
        "waste management violation", "EPA fine", "contamination",
        "permit revocation", "environmental lawsuit",
    ],
    "training_consulting": [
        "fraud", "certification revoked", "lawsuit", "misrepresentation",
    ],
    "instrumentation": [
        "calibration failure", "product recall", "supply delay",
        "quality defect", "regulatory non-compliance",
    ],
    "other": [
        "lawsuit", "investigation", "bankruptcy", "fraud",
    ],
}


# ── Category-specific dimension weight overrides ───────────────────────────
# Default weights: Financial 25%, Operational 20%, Reputational 15%,
#                  Compliance 20%, Geopolitical 10%, Cyber 10%
# These overrides reflect which dimensions matter MORE per category.

CATEGORY_DIMENSION_WEIGHTS: dict[str, dict[str, float]] = {
    "it_software": {
        "financial": 0.20, "operational": 0.15, "reputational": 0.10,
        "compliance": 0.15, "geopolitical": 0.05, "cyber": 0.35,
    },
    "security_services": {
        "financial": 0.15, "operational": 0.30, "reputational": 0.20,
        "compliance": 0.20, "geopolitical": 0.05, "cyber": 0.10,
    },
    "staffing_hr": {
        "financial": 0.20, "operational": 0.25, "reputational": 0.15,
        "compliance": 0.25, "geopolitical": 0.05, "cyber": 0.10,
    },
    "professional_services": {
        "financial": 0.60, "operational": 0.05, "reputational": 0.15,
        "compliance": 0.10, "geopolitical": 0.05, "cyber": 0.05,
    },
    "industrial_engineering": {
        "financial": 0.25, "operational": 0.30, "reputational": 0.10,
        "compliance": 0.15, "geopolitical": 0.15, "cyber": 0.05,
    },
    "lab_scientific": {
        "financial": 0.20, "operational": 0.25, "reputational": 0.10,
        "compliance": 0.30, "geopolitical": 0.05, "cyber": 0.10,
    },
    "energy_utilities": {
        "financial": 0.20, "operational": 0.20, "reputational": 0.10,
        "compliance": 0.20, "geopolitical": 0.25, "cyber": 0.05,
    },
}

# Default weights (used when category has no override)
DEFAULT_DIMENSION_WEIGHTS: dict[str, float] = {
    "financial": 0.25, "operational": 0.20, "reputational": 0.15,
    "compliance": 0.20, "geopolitical": 0.10, "cyber": 0.10,
}


# ── Category-specific severity boosters ────────────────────────────────────
# Certain keywords should be scored HIGHER for specific categories.
# E.g., "breach" is critical for IT but only medium for industrial.

CATEGORY_SEVERITY_BOOSTS: dict[str, dict[str, str]] = {
    "it_software": {
        "breach": "critical", "ransomware": "critical", "outage": "high",
        "data leak": "critical", "CVE": "high", "vulnerability": "high",
    },
    "industrial_engineering": {
        "recall": "critical", "shutdown": "critical", "explosion": "critical",
        "safety incident": "critical", "production halt": "high",
    },
    "lab_scientific": {
        "contamination": "critical", "FDA warning": "critical",
        "recall": "critical", "calibration": "high",
    },
    "security_services": {
        "incident": "high", "negligence": "critical", "assault": "critical",
        "licensing": "high",
    },
    "professional_services": {
        "fraud": "critical", "SEC": "critical", "investigation": "high",
        "malpractice": "critical",
    },
}


def get_category(parent_name: str) -> str:
    """
    Look up the business category for a supplier's parent company.
    Returns 'other' if the parent isn't in the mapping.
    """
    return SUPPLIER_CATEGORIES.get(parent_name, "other")


def get_category_risk_keywords(category: str) -> list[str]:
    """Get category-specific risk keywords for GNews query augmentation."""
    return CATEGORY_RISK_KEYWORDS.get(category, CATEGORY_RISK_KEYWORDS["other"])


def get_dimension_weights(category: str) -> dict[str, float]:
    """Get the dimension weight distribution for a category."""
    return CATEGORY_DIMENSION_WEIGHTS.get(category, DEFAULT_DIMENSION_WEIGHTS)


def get_severity_boosts(category: str) -> dict[str, str]:
    """Get category-specific severity overrides for certain keywords."""
    return CATEGORY_SEVERITY_BOOSTS.get(category, {})


# Human-readable labels
CATEGORY_LABELS: dict[str, str] = {
    "security_services": "Security Services",
    "it_software": "IT / Software",
    "staffing_hr": "Staffing / HR",
    "professional_services": "Professional Services",
    "industrial_engineering": "Industrial / Engineering",
    "lab_scientific": "Lab / Scientific Equipment",
    "facility_building": "Facility / Building",
    "advertising_media": "Advertising / Media",
    "energy_utilities": "Energy / Utilities",
    "employee_benefits": "Employee Benefits",
    "packaging": "Packaging",
    "environmental_services": "Environmental Services",
    "training_consulting": "Training / Consulting",
    "instrumentation": "Instrumentation",
    "other": "Other",
}
