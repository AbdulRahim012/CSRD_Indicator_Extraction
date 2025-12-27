"""
Indicator-by-indicator extraction with minimal memory footprint.
Extracts one indicator at a time, processing only relevant pages.
"""
import os
import re
import gc
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from openai import OpenAI

from src.indicators import INDICATORS
from src.chunker import find_pages_for_indicator, extract_pages_on_demand
from src.embeddings import ChunkIndex
from src.models import ExtractionResult
from src.prompts import (
    SYSTEM_PROMPT, 
    EXTRACTION_PROMPT, 
    build_search_queries,
    get_indicator_guidance,
    get_validation_rules,
)
from src.verification import verify_extraction

MODEL_NAME = os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo-0125")
TOP_K_CHUNKS = 10


def normalize_unit(unit: str, indicator_id: str, indicators_list: list) -> str:
    """Normalize unit to standard format, fallback to expected unit."""
    if not unit:
        for ind in indicators_list:
            if ind["id"] == indicator_id:
                return ind["unit"]
        return None
    
    unit_lower = unit.lower().strip()
    
    unit_map = {
        "tonnes co2": "tCO2e", "tonnes co2e": "tCO2e", "tco2eq": "tCO2e",
        "tco2e": "tCO2e", "t co2e": "tCO2e", "metric tons co2": "tCO2e",
        "megawatt hours": "MWh", "mwh": "MWh", "gwh": "GWh",
        "gigajoules": "GJ", "gj": "GJ",
        "%": "%", "percent": "%", "percentage": "%",
        "eur": "€", "euro": "€", "euros": "€",
        "million": "€M", "billion": "€B", "€m": "€M", "€b": "€B",
        "hours": "hours", "days": "days", "year": "year",
        "fte": "FTE", "employees": "FTE", "headcount": "FTE",
    }
    
    if unit_lower in unit_map:
        return unit_map[unit_lower]
    
    for key, normalized in unit_map.items():
        if key in unit_lower:
            return normalized
    
    return unit


def extract_indicator_on_demand(
    indicator: dict,
    pdf_path: Path,
    client: OpenAI,
    company: str,
    report_year: int,
) -> Dict[str, Any]:
    """
    Extract a single indicator by:
    1. Finding candidate pages with keywords
    2. Extracting only those pages
    3. Building embeddings for those pages
    4. Searching and extracting
    5. Freeing memory
    """
    indicator_id = indicator["id"]
    indicator_name = indicator["name"]
    
    # Step 1: Find candidate pages (quick keyword scan)
    keywords = indicator.get("keywords", []) + [indicator_name]
    candidate_pages = find_pages_for_indicator(pdf_path, keywords, max_pages=12)
    
    if not candidate_pages:
        print(f"         No pages found, returning null")
        return {
            "value": None,
            "unit": None,
            "source_quote": None,
            "source_page": None,
            "source_section": None,
            "notes": "No pages found with relevant keywords",
        }
    
    # Step 2: Extract only these pages with full table extraction
    chunks = extract_pages_on_demand(pdf_path, candidate_pages)
    
    if not chunks or not any(chunk.get("combined") for chunk in chunks):
        print(f"         No content extracted, returning null")
        return {
            "value": None,
            "unit": None,
            "source_quote": None,
            "source_page": None,
            "source_section": None,
            "notes": "Pages found but no extractable content",
        }
    
    gc.collect()
    time.sleep(0.3)
    
    # Step 3: Build embeddings only for these chunks
    print(f"         Building embeddings for {len(chunks)} chunks...")
    index = ChunkIndex(chunks, client)
    
    gc.collect()
    time.sleep(0.2)
    
    # Step 4: Search with multiple queries
    queries = build_search_queries(indicator)
    
    all_results = []
    for query in queries:
        results = index.search(query, top_k=TOP_K_CHUNKS)
        all_results.extend(results)
    
    # Deduplicate and sort by score
    seen_pages = set()
    unique_results = []
    for chunk, score in all_results:
        page = chunk["page"]
        if page not in seen_pages:
            seen_pages.add(page)
            unique_results.append((chunk, score))
    
    unique_results.sort(key=lambda x: x[1], reverse=True)
    top_chunks = unique_results[:TOP_K_CHUNKS]
    
    # Step 5: Combine text from top chunks
    combined_parts = []
    pages_used = []
    for chunk, score in top_chunks:
        page_num = chunk["page"]
        pages_used.append(page_num)
        text = chunk["combined"]
        combined_parts.append(f"--- PAGE {page_num} ---\n{text}")
    
    combined_text = "\n\n".join(combined_parts)
    
    # Truncate if needed
    if len(combined_text) > 25000:
        combined_text = combined_text[:25000] + "\n... [truncated]"
    
    # Step 6: Get guidance and validation
    guidance = get_indicator_guidance(indicator_id)
    validation = get_validation_rules(indicator_id)
    
    # Step 7: Format prompt
    prompt = EXTRACTION_PROMPT.format(
        indicator_name=indicator_name,
        expected_unit=indicator["unit"],
        report_year=report_year,
        extra_guidance=guidance,
        validation_rules=validation,
        pages=sorted(pages_used),
        text=combined_text,
    )
    
    # Step 8: Call LLM
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.0,
            response_format={"type": "json_object"},
        )
        
        result_text = response.choices[0].message.content
        extracted = json.loads(result_text)
        extracted["pages_searched"] = sorted(pages_used)
        
    except json.JSONDecodeError:
        # Try regex fallback
        try:
            match = re.search(r'"value"\s*:\s*([^,}]+)', result_text)
            if match:
                value_str = match.group(1).strip().strip('"')
                extracted = {
                    "value": value_str if value_str != "null" else None,
                    "unit": None,
                    "source_quote": None,
                    "source_page": None,
                    "source_section": None,
                    "notes": "JSON parsing error, extracted via regex",
                    "pages_searched": sorted(pages_used),
                }
            else:
                extracted = {
                    "value": None,
                    "unit": None,
                    "source_quote": None,
                    "source_page": None,
                    "source_section": None,
                    "notes": "LLM JSON parsing error",
                    "pages_searched": sorted(pages_used),
                }
        except:
            extracted = {
                "value": None,
                "unit": None,
                "source_quote": None,
                "source_page": None,
                "source_section": None,
                "notes": "LLM error",
                "pages_searched": sorted(pages_used),
            }
    
    except Exception as e:
        print(f"         Error: {e}")
        extracted = {
            "value": None,
            "unit": None,
            "source_quote": None,
            "source_page": None,
            "source_section": None,
            "notes": f"LLM error: {str(e)}",
            "pages_searched": sorted(pages_used),
        }
    
    # Step 9: Cleanup
    if hasattr(index, 'cleanup'):
        index.cleanup()
    del index
    del chunks
    gc.collect()
    time.sleep(0.2)
    
    return extracted


def validate_extracted_value(indicator_id: str, value: Any) -> tuple:
    """Validate extracted value against expected ranges."""
    if value is None:
        return True, None
    
    try:
        if isinstance(value, str):
            if indicator_id == "env_net_zero_year":
                year = int(value)
                if 2025 <= year <= 2060:
                    return True, None
                return False, f"Year {year} outside expected range"
            value = float(value.replace(",", "").replace(" ", ""))
        
        num = float(value)
        
        validations = {
            "env_scope1": (0, 10000000),
            "env_scope2": (0, 10000000),
            "env_scope3": (0, 100000000),
            "env_intensity": (0, 10000),
            "env_energy": (0, 10000000),
            "env_renewable_pct": (0, 100),
            "env_green_finance": (0, 1000000),
            "soc_employees": (100, 500000),
            "soc_female_pct": (0, 100),
            "soc_gender_pay_gap": (-50, 100),
            "soc_training_hours": (0, 500),
            "soc_turnover": (0, 100),
            "soc_accidents": (0, 10000),
            "soc_collective_bargaining": (0, 100),
            "gov_board_female": (0, 100),
            "gov_board_meetings": (1, 100),
            "gov_corruption_incidents": (0, 1000),
            "gov_payment_period": (0, 500),
            "gov_suppliers_esg": (0, 100),
        }
        
        if indicator_id in validations:
            min_val, max_val = validations[indicator_id]
            if num < min_val or num > max_val:
                return False, f"Value {num} outside range ({min_val}-{max_val})"
        
        return True, None
        
    except (ValueError, TypeError):
        return True, None


def extract_for_report(
    pdf_path: Path,
    company: str,
    report_year: int
) -> List[ExtractionResult]:
    """
    Extract all indicators one at a time with minimal memory footprint.
    Each indicator processes only its relevant pages.
    """
    print(f"\n{'='*60}")
    print(f"Processing {company} ({pdf_path.name})")
    print(f"{'='*60}")
    
    client = OpenAI()
    results = []
    
    # Process each indicator independently
    for i, indicator in enumerate(INDICATORS, 1):
        print(f"\n  [{i}/20] {indicator['name']}...")
        
        try:
            # Extract indicator (this handles page finding, extraction, embedding, and LLM call)
            extracted = extract_indicator_on_demand(
                indicator, pdf_path, client, company, report_year
            )
            
            # Get source text for verification
            source_page = extracted.get("source_page")
            source_text = ""
            
            if source_page and isinstance(source_page, int):
                # Re-extract just this page for verification
                try:
                    verification_chunks = extract_pages_on_demand(pdf_path, [source_page])
                    if verification_chunks:
                        source_text = verification_chunks[0].get("combined", "")
                except:
                    pass
            
            # Verify extraction
            verified = verify_extraction(
                extracted=extracted,
                indicator=indicator,
                source_text=source_text,
                expected_year=report_year,
            )
            
            # Normalize unit
            raw_unit = verified.get("unit")
            normalized_unit = normalize_unit(raw_unit, indicator["id"], INDICATORS)
            
            # Validate value
            raw_value = verified.get("value")
            is_valid, validation_warning = validate_extracted_value(indicator["id"], raw_value)
            
            # Process value for display
            if raw_value is not None:
                display_value = str(raw_value)
            else:
                display_value = "Not Disclosed"
            
            # Process source page
            source_page = verified.get("source_page")
            if source_page:
                if isinstance(source_page, str):
                    match = re.search(r'\d+', source_page)
                    source_page = int(match.group(0)) if match else None
                else:
                    source_page = int(source_page) if source_page else None
            
            # Build notes
            notes_parts = []
            if verified.get("verification_notes"):
                notes_parts.append(verified["verification_notes"])
            if verified.get("notes"):
                notes_parts.append(verified["notes"])
            if validation_warning:
                notes_parts.append(f"WARNING: {validation_warning}")
            notes = "; ".join(notes_parts) if notes_parts else None
            
            # Get confidence
            confidence = verified.get("verified_confidence", 0.0)
            if not is_valid:
                confidence *= 0.5
            
            # Log result
            conf_str = f"{confidence:.0%}"
            if display_value == "Not Disclosed":
                print(f"         -> Not Disclosed")
            else:
                print(f"         -> {display_value} {normalized_unit or ''} (confidence: {conf_str})")
            
            result = ExtractionResult(
                indicator_id=indicator["id"],
                company=company,
                report_year=report_year,
                value=display_value,
                unit=normalized_unit,
                confidence=confidence,
                source_page=source_page,
                source_section=verified.get("source_section"),
                notes=notes,
            )
            results.append(result)
            
        except Exception as e:
            print(f"         ERROR: {e}")
            result = ExtractionResult(
                indicator_id=indicator["id"],
                company=company,
                report_year=report_year,
                value="Not Disclosed",
                unit=None,
                confidence=0.0,
                source_page=None,
                source_section=None,
                notes=f"Extraction error: {str(e)}",
            )
            results.append(result)
        
        # Aggressive cleanup after each indicator
        gc.collect()
        time.sleep(0.5)
    
    # Summary
    disclosed = sum(1 for r in results if r.value != "Not Disclosed")
    avg_conf = sum(r.confidence for r in results) / len(results) if results else 0
    print(f"\n  ✓ Summary: {disclosed}/20 indicators extracted, avg confidence: {avg_conf:.0%}")
    
    return results
