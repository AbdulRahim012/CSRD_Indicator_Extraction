"""
Maximum accuracy extraction prompts with multi-query search and validation.
"""

SYSTEM_PROMPT = """You are an expert sustainability data extraction assistant. Your goal is 100% accuracy.

EXTRACTION RULES:
1. Extract ONLY values explicitly stated in the text - NEVER guess or infer
2. You MUST quote the exact text (10-50 words) where you found the value
3. Return numbers WITHOUT thousand separators (2875 not 2,875)
4. If value is genuinely not in the text, return null

YEAR RULES (CRITICAL):
5. Extract ONLY 2024 values - look for "2024", "FY2024", "31/12/2024" columns
6. In tables, 2024 is usually the RIGHTMOST data column
7. If you see "2023" in your quote but not "2024", the value is WRONG - return null
8. Double-check: Is this really the 2024 figure?

VALUE VALIDATION:
9. Scope emissions: Usually thousands to millions of tCO2e
10. Percentages: Must be 0-100
11. Employee counts: Usually thousands to hundreds of thousands
12. Net zero years: 2030, 2040, or 2050 typically
13. Accidents: Usually 0-500 for large companies
14. Board meetings: Usually 6-20 per year

SEARCH STRATEGY:
15. First check TABLES - most KPIs are in structured tables
16. Then check narrative text for statements like "In 2024, we..."
17. Look for section headers: "Environmental", "Climate", "Social", "Governance"
"""

EXTRACTION_PROMPT = """Extract this indicator with 100% accuracy:

INDICATOR: {indicator_name}
UNIT: {expected_unit}
YEAR: {report_year}

{extra_guidance}

VALIDATION:
{validation_rules}

TEXT FROM PAGES {pages}:
\"\"\"
{text}
\"\"\"

STEP-BY-STEP:
1. Scan all tables for this indicator
2. Check narrative paragraphs
3. Find the {report_year} value specifically
4. Verify the value makes sense for this indicator type
5. Quote 10-50 words including the value AND year context

Return ONLY valid JSON (no markdown, no code blocks):
{{
    "value": <number without commas, or year as string like "2050", or null>,
    "unit": <string>,
    "source_quote": <10-50 word quote showing value WITH year>,
    "source_page": <page number>,
    "source_section": <section/table name>,
    "confidence_reason": <why you're confident this is correct>,
    "notes": <any caveats>
}}

CRITICAL: 
- Return ONLY the JSON object, nothing else
- If you cannot find the EXACT value for {report_year} with a clear source quote, return {{"value": null, "unit": null, "source_quote": null, "source_page": null, "source_section": null, "confidence_reason": "Value not found", "notes": "Not found in provided text"}}
- Do NOT guess or infer values"""


# Multi-query search - multiple queries per indicator for better coverage
SEARCH_QUERIES = {
    "env_scope1": [
        "Scope 1 GHG emissions tCO2e direct emissions total 2024",
        "direct greenhouse gas emissions carbon footprint operations",
        "Scope 1 emissions fuel combustion vehicles heating",
        "GHG emissions breakdown scope 1 2 3 table",
    ],
    "env_scope2": [
        "Scope 2 GHG emissions tCO2e indirect electricity 2024",
        "purchased electricity emissions location-based market-based",
        "indirect emissions energy consumption",
        "GHG emissions breakdown scope 1 2 3 table",
    ],
    "env_scope3": [
        "Scope 3 GHG emissions tCO2e value chain financed 2024",
        "financed emissions category 15 investments loans",
        "upstream downstream emissions supply chain",
        "total indirect emissions scope 3 categories",
    ],
    "env_intensity": [
        "GHG emissions intensity per revenue million euro",
        "carbon intensity tCO2e per €M revenue",
        "emissions per revenue intensity ratio",
        "carbon footprint per euro revenue turnover",
    ],
    "env_energy": [
        "total energy consumption MWh gigajoules 2024",
        "energy use electricity gas consumption",
        "energy consumption by source renewable",
        "total energy MWh GJ buildings operations",
    ],
    "env_renewable_pct": [
        "renewable energy percentage share 2024",
        "green electricity certified renewable",
        "% renewable energy consumption",
        "clean energy solar wind percentage",
    ],
    "env_net_zero_year": [
        "net zero target year 2030 2040 2050 commitment",
        "carbon neutral by climate neutral target",
        "net-zero emissions target date goal",
        "decarbonization pathway target year",
        "achieve net zero by operations value chain",
    ],
    "env_green_finance": [
        "green financing sustainable finance billion million 2024",
        "green bonds ESG lending sustainable loans",
        "climate finance mobilized invested",
        "sustainable finance framework volume",
    ],
    "soc_employees": [
        "total employees headcount FTE 2024",
        "number of employees workforce size",
        "full-time equivalent staff permanent",
        "employee headcount year-end",
    ],
    "soc_female_pct": [
        "female employees women percentage workforce 2024",
        "gender diversity % women employees",
        "women in workforce female representation",
        "gender breakdown employees male female",
    ],
    "soc_gender_pay_gap": [
        "gender pay gap wage gap percentage 2024",
        "equal pay difference male female salary",
        "pay equity gender remuneration gap",
        "median pay gap men women",
    ],
    "soc_training_hours": [
        "training hours per employee average 2024",
        "learning development hours FTE",
        "employee training average hours",
        "professional development hours per person",
    ],
    "soc_turnover": [
        "employee turnover rate attrition 2024",
        "staff turnover voluntary leaving rate",
        "employee departure resignation rate",
        "workforce turnover percentage",
    ],
    "soc_accidents": [
        "work-related accidents injuries count 2024",
        "occupational accidents safety incidents",
        "LTIR lost time injury rate recordable",
        "workplace injuries fatalities accidents number",
        "health safety accidents incidents reported",
    ],
    "soc_collective_bargaining": [
        "collective bargaining coverage union 2024",
        "employees covered collective agreement",
        "trade union coverage labor agreement",
        "workers covered bargaining percentage",
    ],
    "gov_board_female": [
        "board female directors women percentage 2024",
        "women on board gender diversity directors",
        "board composition female representation",
        "supervisory board gender women percentage",
    ],
    "gov_board_meetings": [
        "board meetings number sessions held 2024",
        "Board met times during year",
        "number of board meetings plenary",
        "board meeting attendance frequency",
    ],
    "gov_corruption_incidents": [
        "corruption incidents bribery cases 2024",
        "confirmed corruption ethics violations",
        "anti-corruption incidents reported",
        "bribery cases compliance violations",
    ],
    "gov_payment_period": [
        "payment period suppliers days average 2024",
        "days payable outstanding DPO suppliers",
        "supplier payment terms average days",
        "accounts payable days payment period",
    ],
    "gov_suppliers_esg": [
        "suppliers screened ESG assessment 2024",
        "supply chain ESG evaluation percentage",
        "supplier sustainability screening",
        "third party ESG assessment vendors",
    ],
}


# Detailed guidance with validation rules
INDICATOR_GUIDANCE = {
    "env_scope1": """
WHAT TO FIND: Total Scope 1 (direct) GHG emissions in tCO2e or tCO2eq
WHERE TO LOOK: Environmental section, GHG emissions table, Climate/Carbon disclosure
TYPICAL VALUES: 10,000 - 500,000 tCO2e for large banks
COMMON LABELS: "Scope 1", "Direct emissions", "GHG emissions (Scope 1)"
""",
    
    "env_scope2": """
WHAT TO FIND: Total Scope 2 (indirect) GHG emissions in tCO2e
WHERE TO LOOK: Environmental section, GHG emissions table
TYPICAL VALUES: 20,000 - 300,000 tCO2e
NOTE: May show "location-based" and "market-based" - prefer location-based
COMMON LABELS: "Scope 2", "Indirect emissions", "Purchased electricity emissions"
""",
    
    "env_scope3": """
WHAT TO FIND: Total Scope 3 GHG emissions in tCO2e (INCLUDING financed emissions for banks)
WHERE TO LOOK: Environmental section, often separate financed emissions section
TYPICAL VALUES: 500,000 - 50,000,000+ tCO2e (banks have large financed emissions)
NOTE: For banks, Category 15 (investments) is usually the largest
COMMON LABELS: "Scope 3", "Value chain emissions", "Financed emissions"
""",
    
    "env_intensity": """
WHAT TO FIND: GHG emissions per revenue (tCO2e per €M or similar)
WHERE TO LOOK: Environmental KPIs, efficiency metrics
TYPICAL VALUES: 10 - 1000 tCO2e per €M revenue
NOTE: NOT per-employee or per-sqm - must be per REVENUE
COMMON LABELS: "Carbon intensity", "Emissions intensity", "tCO2e/€M"
""",
    
    "env_energy": """
WHAT TO FIND: TOTAL energy consumption in MWh or GJ
WHERE TO LOOK: Environmental section, Energy table
TYPICAL VALUES: 100,000 - 2,000,000 MWh for large banks
NOTE: Should be TOTAL, not per-employee. 1 GJ = 0.278 MWh
COMMON LABELS: "Total energy consumption", "Energy use"
""",
    
    "env_renewable_pct": """
WHAT TO FIND: Percentage of energy from renewable sources
WHERE TO LOOK: Environmental section, Energy mix
TYPICAL VALUES: 30% - 100%
COMMON LABELS: "Renewable energy share", "% renewable", "Green electricity"
""",
    
    "env_net_zero_year": """
WHAT TO FIND: TARGET YEAR for achieving net zero (a future year like 2030, 2040, 2050)
WHERE TO LOOK: Climate strategy, Decarbonization section, CEO letter, Sustainability highlights
TYPICAL VALUES: 2030, 2040, 2050
SEARCH FOR: "net zero by", "carbon neutral by", "climate neutral by", "achieve by"
NOTE: Return just the year (e.g., 2050). May have different targets for operations vs value chain.
COMMON PHRASES: "net zero by 2050", "carbon neutral by 2030", "climate neutrality target"
""",
    
    "env_green_finance": """
WHAT TO FIND: Volume of green/sustainable financing in € millions or billions
WHERE TO LOOK: Sustainable finance section, ESG lending, Green bonds
TYPICAL VALUES: €1-100 billion cumulative, €1-20 billion annual
NOTE: May be cumulative since inception or annual - note which
COMMON LABELS: "Sustainable finance", "Green financing", "ESG loans", "Climate finance"
""",
    
    "soc_employees": """
WHAT TO FIND: Total number of employees (FTE or headcount)
WHERE TO LOOK: HR section, "Our People", Employee data table
TYPICAL VALUES: 5,000 - 200,000 employees
NOTE: Should be year-end 2024 figure, may be FTE or headcount
COMMON LABELS: "Total employees", "Headcount", "FTE", "Workforce"
""",
    
    "soc_female_pct": """
WHAT TO FIND: Percentage of female employees in TOTAL workforce
WHERE TO LOOK: Diversity section, HR metrics, Gender table
TYPICAL VALUES: 40% - 60%
NOTE: Total workforce, not just management
COMMON LABELS: "% women", "Female employees", "Gender diversity"
""",
    
    "soc_gender_pay_gap": """
WHAT TO FIND: Gender pay gap as percentage
WHERE TO LOOK: Pay equity section, Remuneration report, Gender equality
TYPICAL VALUES: 5% - 30% (women earning less)
NOTE: May be median or mean - extract what's reported
COMMON LABELS: "Gender pay gap", "Pay gap", "Wage gap"
""",
    
    "soc_training_hours": """
WHAT TO FIND: AVERAGE training hours PER employee
WHERE TO LOOK: HR section, Learning & Development, Training metrics
TYPICAL VALUES: 15 - 60 hours per employee
NOTE: Must be PER EMPLOYEE average, not total hours
COMMON LABELS: "Training hours per employee", "Average training hours"
""",
    
    "soc_turnover": """
WHAT TO FIND: Employee turnover rate as percentage
WHERE TO LOOK: HR section, Employee metrics table
TYPICAL VALUES: 5% - 20%
COMMON LABELS: "Turnover rate", "Attrition", "Employee turnover"
""",
    
    "soc_accidents": """
WHAT TO FIND: NUMBER (count) of work-related accidents/injuries
WHERE TO LOOK: Health & Safety section, HR metrics, ESRS S1 disclosures
TYPICAL VALUES: 0 - 500 for office-based companies like banks
SEARCH FOR: "accidents", "injuries", "incidents", "LTIR", "TRIR", "recordable"
NOTE: May be expressed as rate (LTIR) - look for absolute number too
COMMON LABELS: "Work-related accidents", "Occupational injuries", "Safety incidents"
""",
    
    "soc_collective_bargaining": """
WHAT TO FIND: Percentage of employees covered by collective bargaining
WHERE TO LOOK: Labor relations, Employee rights, Social section
TYPICAL VALUES: 20% - 100% (varies by country)
COMMON LABELS: "Collective bargaining coverage", "Union coverage"
""",
    
    "gov_board_female": """
WHAT TO FIND: Percentage of women on the Board of Directors
WHERE TO LOOK: Corporate Governance, Board composition, Diversity
TYPICAL VALUES: 20% - 50%
NOTE: Main Board (Supervisory Board or Board of Directors)
COMMON LABELS: "Women on board", "Female directors", "Board gender diversity"
""",
    
    "gov_board_meetings": """
WHAT TO FIND: NUMBER of Board meetings held in 2024
WHERE TO LOOK: Corporate Governance, Board activities, Annual meetings
TYPICAL VALUES: 6 - 15 meetings per year
SEARCH FOR: "Board met X times", "X meetings held", "X sessions"
COMMON LABELS: "Board meetings", "Meetings held"
""",
    
    "gov_corruption_incidents": """
WHAT TO FIND: NUMBER of confirmed corruption/bribery incidents
WHERE TO LOOK: Ethics section, Compliance, Anti-corruption
TYPICAL VALUES: 0 for well-governed companies
COMMON LABELS: "Corruption incidents", "Bribery cases", "Ethics violations"
""",
    
    "gov_payment_period": """
WHAT TO FIND: Average days to pay suppliers
WHERE TO LOOK: Supplier relations, Procurement, Payment terms
TYPICAL VALUES: 20 - 90 days
COMMON LABELS: "Payment period", "Days payable", "DPO"
""",
    
    "gov_suppliers_esg": """
WHAT TO FIND: Percentage of suppliers assessed/screened for ESG
WHERE TO LOOK: Supply chain, Procurement, Responsible sourcing
TYPICAL VALUES: 20% - 100%
COMMON LABELS: "Suppliers screened", "ESG assessment", "Supplier evaluation"
""",
}

# Validation rules for each indicator
VALIDATION_RULES = {
    "env_scope1": "Value should be positive, typically 1,000 - 500,000 tCO2e for banks",
    "env_scope2": "Value should be positive, typically 5,000 - 300,000 tCO2e",
    "env_scope3": "Value should be positive, typically 100,000 - 50,000,000 tCO2e for banks (includes financed)",
    "env_intensity": "Value should be positive, typically 10 - 2000 tCO2e per €M revenue",
    "env_energy": "Value should be positive, typically 50,000 - 2,000,000 MWh",
    "env_renewable_pct": "Value must be 0-100%",
    "env_net_zero_year": "Value must be a future year: 2025-2060, typically 2030, 2040, or 2050",
    "env_green_finance": "Value should be positive, in millions or billions of euros",
    "soc_employees": "Value should be positive, typically 1,000 - 200,000",
    "soc_female_pct": "Value must be 0-100%, typically 40-60%",
    "soc_gender_pay_gap": "Value typically 0-40%",
    "soc_training_hours": "Value should be positive, typically 10-80 hours",
    "soc_turnover": "Value must be 0-100%, typically 5-25%",
    "soc_accidents": "Value should be 0 or positive integer, typically 0-500 for office workers",
    "soc_collective_bargaining": "Value must be 0-100%",
    "gov_board_female": "Value must be 0-100%, typically 20-50%",
    "gov_board_meetings": "Value should be positive integer, typically 4-20",
    "gov_corruption_incidents": "Value should be 0 or positive integer, typically 0",
    "gov_payment_period": "Value should be positive, typically 15-120 days",
    "gov_suppliers_esg": "Value must be 0-100%",
}


def build_search_queries(indicator: dict) -> list:
    """Return list of search queries for multi-query search."""
    return SEARCH_QUERIES.get(indicator["id"], [indicator["name"] + " 2024"])


def get_indicator_guidance(indicator_id: str) -> str:
    """Get detailed guidance for an indicator."""
    return INDICATOR_GUIDANCE.get(indicator_id, "")


def get_validation_rules(indicator_id: str) -> str:
    """Get validation rules for an indicator."""
    return VALIDATION_RULES.get(indicator_id, "")
