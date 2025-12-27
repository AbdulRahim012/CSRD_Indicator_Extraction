"""
Enhanced verification module for maximum accuracy.
Cross-checks extracted values against source text.
"""
import re
from typing import Dict, Any, Optional


def normalize_number(value: Any) -> Optional[float]:
    """Convert various number formats to float."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        # Remove thousand separators and whitespace
        cleaned = value.replace(",", "").replace(" ", "").replace("\xa0", "")
        # Handle percentages
        cleaned = cleaned.rstrip("%")
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def value_in_text(value: Any, text: str) -> bool:
    """Check if a value appears in the source text."""
    if value is None or not text:
        return False
    
    text_lower = text.lower()
    
    # For numeric values
    num = normalize_number(value)
    if num is not None:
        # Format variations to check
        formats_to_check = [
            str(int(num)),                              # 2875
            f"{num:,.0f}",                              # 2,875
            f"{num:,.0f}".replace(",", " "),            # 2 875
            f"{num:,.0f}".replace(",", "."),            # 2.875 (European)
            str(num),                                   # 2875.0
            f"{num:.1f}",                               # 2875.0
            f"{num:.2f}",                               # 2875.00
        ]
        
        # Also check for abbreviated forms (millions, billions)
        if num >= 1000000000:
            formats_to_check.extend([
                f"{num/1000000000:.1f}bn",
                f"{num/1000000000:.1f}b",
                f"{num/1000000000:.1f} billion",
            ])
        elif num >= 1000000:
            formats_to_check.extend([
                f"{num/1000000:.1f}m",
                f"{num/1000000:.1f} million",
                f"{num/1000000:.0f} million",
            ])
        
        for fmt in formats_to_check:
            if fmt.lower() in text_lower:
                return True
    
    # For string values (like years)
    if isinstance(value, str):
        if value.lower() in text_lower:
            return True
    
    return False


def quote_contains_value(quote: str, value: Any) -> bool:
    """Check if the source quote contains the extracted value."""
    if not quote or value is None:
        return False
    return value_in_text(value, quote)


def year_in_context(quote: str, text: str, expected_year: int) -> tuple:
    """
    Check if the expected year appears in context.
    Returns (year_found, wrong_year_found).
    """
    combined = (quote or "") + " " + (text or "")
    combined_lower = combined.lower()
    
    year_str = str(expected_year)
    year_found = year_str in combined_lower
    
    # Check for wrong year
    wrong_years = [str(expected_year - 1), str(expected_year - 2)]
    wrong_year_found = any(wy in combined_lower for wy in wrong_years)
    
    return year_found, wrong_year_found


def compute_confidence(
    value: Any,
    source_quote: Optional[str],
    source_text: str,
    indicator: dict,
    expected_year: int,
) -> tuple:
    """
    Compute confidence score based on multiple factors.
    Returns (confidence, notes).
    """
    if value is None:
        return 0.0, "Value not found"
    
    factors = []
    notes = []
    
    # Factor 1: Value in source quote (40%)
    if source_quote:
        if quote_contains_value(source_quote, value):
            factors.append(0.40)
            notes.append("Value in quote")
        else:
            factors.append(0.0)
            notes.append("Value NOT in quote")
    else:
        factors.append(0.0)
        notes.append("No source quote")
    
    # Factor 2: Value in full source text (25%)
    if value_in_text(value, source_text):
        factors.append(0.25)
        notes.append("Value verified in source")
    else:
        factors.append(0.0)
        notes.append("Value NOT in source text")
    
    # Factor 3: Year context (20%)
    year_found, wrong_year = year_in_context(source_quote, source_text, expected_year)
    if year_found and not wrong_year:
        factors.append(0.20)
        notes.append(f"{expected_year} context found")
    elif year_found and wrong_year:
        factors.append(0.10)
        notes.append("Multiple years in context - may be wrong year")
    else:
        factors.append(0.05)
        notes.append("Year context unclear")
    
    # Factor 4: Unit match (15%)
    if indicator.get("unit"):
        expected_unit = indicator["unit"].lower()
        source_lower = source_text.lower() + (source_quote or "").lower()
        unit_keywords = expected_unit.split()
        if any(kw in source_lower for kw in unit_keywords):
            factors.append(0.15)
            notes.append("Unit found")
        else:
            factors.append(0.05)
            notes.append("Unit not confirmed")
    else:
        factors.append(0.10)
    
    confidence = sum(factors)
    return min(confidence, 1.0), "; ".join(notes)


def verify_extraction(
    extracted: Dict[str, Any],
    indicator: dict,
    source_text: str,
    expected_year: int,
) -> Dict[str, Any]:
    """
    Verify extracted data and compute confidence score.
    Returns enhanced extraction dict with verified_confidence.
    """
    value = extracted.get("value")
    source_quote = extracted.get("source_quote")
    
    # Compute confidence
    confidence, verification_notes = compute_confidence(
        value=value,
        source_quote=source_quote,
        source_text=source_text,
        indicator=indicator,
        expected_year=expected_year,
    )
    
    # Apply penalties
    # Penalty for missing quote
    if not source_quote and value is not None:
        confidence *= 0.7
        verification_notes += "; Penalty: no source quote"
    
    # Check for year mismatch warning
    if source_quote:
        year_found, wrong_year = year_in_context(source_quote, "", expected_year)
        if wrong_year and not year_found:
            confidence *= 0.5
            verification_notes += f"; WARNING: May be {expected_year-1} value"
    
    # Copy and enhance result
    result = dict(extracted)
    result["verified_confidence"] = round(confidence, 2)
    result["verification_notes"] = verification_notes
    
    return result
