"""
Enhanced indicator definitions with comprehensive keywords for better search.
"""
from typing import List, Dict, TypedDict


class Indicator(TypedDict):
    id: str
    name: str
    unit: str
    category: str
    keywords: List[str]


INDICATORS: List[Indicator] = [
    # Environmental Indicators (ESRS E1)
    {
        "id": "env_scope1",
        "name": "Total Scope 1 GHG Emissions",
        "unit": "tCO2e",
        "category": "environmental",
        "keywords": ["scope 1", "direct emissions", "ghg", "co2e", "tco2e", "greenhouse gas", "fuel combustion", "fleet"]
    },
    {
        "id": "env_scope2",
        "name": "Total Scope 2 GHG Emissions",
        "unit": "tCO2e",
        "category": "environmental",
        "keywords": ["scope 2", "indirect emissions", "electricity", "purchased energy", "location-based", "market-based", "ghg"]
    },
    {
        "id": "env_scope3",
        "name": "Total Scope 3 GHG Emissions",
        "unit": "tCO2e",
        "category": "environmental",
        "keywords": ["scope 3", "value chain", "financed emissions", "category 15", "upstream", "downstream", "indirect"]
    },
    {
        "id": "env_intensity",
        "name": "GHG Emissions Intensity",
        "unit": "tCO2e per €M revenue",
        "category": "environmental",
        "keywords": ["intensity", "per revenue", "per million", "carbon intensity", "emissions per", "tco2e/€m"]
    },
    {
        "id": "env_energy",
        "name": "Total Energy Consumption",
        "unit": "MWh or GJ",
        "category": "environmental",
        "keywords": ["energy consumption", "total energy", "mwh", "gj", "gigajoules", "electricity consumption", "energy use"]
    },
    {
        "id": "env_renewable_pct",
        "name": "Renewable Energy Percentage",
        "unit": "%",
        "category": "environmental",
        "keywords": ["renewable", "green energy", "clean energy", "renewable electricity", "solar", "wind", "certified renewable"]
    },
    {
        "id": "env_net_zero_year",
        "name": "Net Zero Target Year",
        "unit": "year",
        "category": "environmental",
        "keywords": ["net zero", "net-zero", "carbon neutral", "climate neutral", "by 2030", "by 2040", "by 2050", "target year", "commitment"]
    },
    {
        "id": "env_green_finance",
        "name": "Green Financing Volume",
        "unit": "€ millions",
        "category": "environmental",
        "keywords": ["green finance", "sustainable finance", "green bond", "esg lending", "climate finance", "sustainable lending", "green loans"]
    },
    
    # Social Indicators (ESRS S1)
    {
        "id": "soc_employees",
        "name": "Total Employees",
        "unit": "FTE",
        "category": "social",
        "keywords": ["employees", "fte", "headcount", "workforce", "staff", "total number of employees", "year-end"]
    },
    {
        "id": "soc_female_pct",
        "name": "Female Employees",
        "unit": "%",
        "category": "social",
        "keywords": ["female", "women", "gender diversity", "% women", "female employees", "gender split", "women in workforce"]
    },
    {
        "id": "soc_gender_pay_gap",
        "name": "Gender Pay Gap",
        "unit": "%",
        "category": "social",
        "keywords": ["gender pay gap", "pay gap", "wage gap", "equal pay", "pay equity", "remuneration gap", "salary difference"]
    },
    {
        "id": "soc_training_hours",
        "name": "Training Hours per Employee",
        "unit": "hours",
        "category": "social",
        "keywords": ["training hours", "hours per employee", "learning hours", "development hours", "average training", "l&d"]
    },
    {
        "id": "soc_turnover",
        "name": "Employee Turnover Rate",
        "unit": "%",
        "category": "social",
        "keywords": ["turnover", "attrition", "leaving rate", "resignation", "employee departure", "voluntary turnover"]
    },
    {
        "id": "soc_accidents",
        "name": "Work-Related Accidents",
        "unit": "count",
        "category": "social",
        "keywords": ["accidents", "injuries", "work-related", "occupational", "safety incidents", "ltir", "trir", "recordable", "lost time injury"]
    },
    {
        "id": "soc_collective_bargaining",
        "name": "Collective Bargaining Coverage",
        "unit": "%",
        "category": "social",
        "keywords": ["collective bargaining", "union", "labor agreement", "collective agreement", "workers covered", "trade union"]
    },
    
    # Governance Indicators (ESRS G1 & ESRS 2)
    {
        "id": "gov_board_female",
        "name": "Board Female Representation",
        "unit": "%",
        "category": "governance",
        "keywords": ["board", "female directors", "women on board", "gender diversity board", "supervisory board", "board composition"]
    },
    {
        "id": "gov_board_meetings",
        "name": "Board Meetings",
        "unit": "count/year",
        "category": "governance",
        "keywords": ["board meetings", "meetings held", "times met", "sessions", "plenary meetings", "board met"]
    },
    {
        "id": "gov_corruption_incidents",
        "name": "Corruption Incidents",
        "unit": "count",
        "category": "governance",
        "keywords": ["corruption", "bribery", "ethics violations", "anti-corruption", "incidents confirmed", "compliance violations"]
    },
    {
        "id": "gov_payment_period",
        "name": "Avg Payment Period to Suppliers",
        "unit": "days",
        "category": "governance",
        "keywords": ["payment period", "days payable", "supplier payment", "payment terms", "dpo", "accounts payable days"]
    },
    {
        "id": "gov_suppliers_esg",
        "name": "Suppliers Screened for ESG",
        "unit": "%",
        "category": "governance",
        "keywords": ["suppliers screened", "supplier esg", "supply chain assessment", "vendor evaluation", "supplier sustainability", "third party screening"]
    },
]


def indicator_by_id(indicator_id: str) -> Indicator:
    for ind in INDICATORS:
        if ind["id"] == indicator_id:
            return ind
    raise KeyError(indicator_id)
