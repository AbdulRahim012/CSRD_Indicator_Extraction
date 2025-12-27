#!/usr/bin/env python3
"""
CSRD Sustainability Indicator Extraction Pipeline
==================================================
Main runner script that uses src/ modules for extraction.

Usage:
    python run.py                    # Process all 3 reports
    python run.py --report aib       # Process single report
    python run.py --report bbva
    python run.py --report bpce
"""

import argparse
import gc
import os
import resource
import sqlite3
import sys
import time
import traceback
from pathlib import Path
from typing import List, Dict

import pandas as pd
from dotenv import load_dotenv

# Load environment variables first
load_dotenv()

# Import from src modules
from src.extract import extract_for_report
from src.indicators import INDICATORS


# ============================================================================
# CONFIGURATION
# ============================================================================

OUTPUT_DIR = Path("output")

REPORTS = {
    "aib": {
        "path": Path("aib-group-plc-afr-report-2024.pdf"),
        "company": "AIB",
        "year": 2024,
    },
    "bbva": {
        "path": Path("5_2_ENG_2024_Consolidated_Annual_Accounts_and_Management_Report.pdf"),
        "company": "BBVA",
        "year": 2024,
    },
    "bpce": {
        "path": Path("bpce-urd-2024.pdf"),
        "company": "BPCE",
        "year": 2024,
    },
}


# ============================================================================
# SAVING FUNCTIONS
# ============================================================================

def save_results(results: List[Dict], company: str = None):
    """Save results to CSV and SQLite."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    df_all = pd.DataFrame(results)
    
    # Save individual company CSV (filter by company)
    if company:
        df_company = df_all[df_all["company"] == company].copy()
        csv_path = OUTPUT_DIR / f"{company.lower()}_indicators.csv"
        df_company.to_csv(csv_path, index=False)
        print(f"    Saved: {csv_path}")
    
    # Save combined CSV (all companies)
    combined_path = OUTPUT_DIR / "all_indicators.csv"
    df_all.to_csv(combined_path, index=False)
    print(f"    Saved: {combined_path}")
    
    # Save to SQLite (all companies, replace mode to avoid duplicates)
    db_path = OUTPUT_DIR / "extractions.sqlite"
    with sqlite3.connect(db_path) as conn:
        df_all.to_sql("extractions", conn, if_exists="replace", index=False)
    print(f"    Saved: {db_path}")


# ============================================================================
# MAIN PROCESSING
# ============================================================================

def process_report(report_key: str) -> List[Dict]:
    """Process a single report and return extracted data."""
    
    report = REPORTS[report_key]
    print(f"\n{'='*60}")
    print(f"Processing {report['company']} ({report['path'].name})")
    print(f"{'='*60}")
    
    results = []
    
    try:
        # Use the extract_for_report function from src/extract.py
        extraction_results = extract_for_report(
            report["path"], 
            report["company"], 
            report["year"]
        )
        
        # Convert ExtractionResult objects to dicts
        for r in extraction_results:
            results.append(r.model_dump())
        
        print(f"    Completed: {len(results)} indicators extracted")
        
    except Exception as e:
        print(f"    FATAL ERROR processing {report['company']}: {e}")
        traceback.print_exc()
        
        # Return error results for all indicators
        for indicator in INDICATORS:
            results.append({
                "indicator_id": indicator["id"],
                "company": report["company"],
                "report_year": report["year"],
                "value": "Error",
                "unit": None,
                "confidence": 0.0,
                "source_page": None,
                "source_section": None,
                "notes": f"Report processing failed: {str(e)}",
            })
    
    # Memory cleanup
    gc.collect()
    
    return results


def set_resource_limits():
    """Set resource limits to prevent system hangs."""
    try:
        # Set CPU time limit (soft: 2 hours, hard: 3 hours)
        resource.setrlimit(resource.RLIMIT_CPU, (7200, 10800))
        
        # Set memory limit (soft: 4GB, hard: 6GB) - adjust based on your system
        # Note: This is a soft limit - the OS may still allow more
        try:
            # Memory limit in bytes (4GB)
            mem_limit = 4 * 1024 * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (mem_limit, mem_limit * 1.5))
        except (ValueError, OSError):
            # Some systems don't support RLIMIT_AS
            pass
        
        # Lower process priority (nice value) - makes it less aggressive
        try:
            os.nice(5)  # Increase nice value (lower priority)
        except (OSError, AttributeError):
            # Windows or permission issue
            pass
        
        print("    Resource limits set (CPU: 2h soft, Memory: 4GB soft, Priority: lowered)")
    except Exception as e:
        print(f"    Warning: Could not set resource limits: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract sustainability indicators from CSRD reports"
    )
    parser.add_argument(
        "--report", 
        choices=["aib", "bbva", "bpce"], 
        help="Process single report (default: all)"
    )
    args = parser.parse_args()
    
    # Set resource limits first
    set_resource_limits()
    
    print("\n" + "="*60)
    print("CSRD Sustainability Indicator Extraction Pipeline")
    print("="*60)
    print(f"Output directory: {OUTPUT_DIR}/")
    
    # Determine which reports to process
    if args.report:
        reports_to_process = [args.report]
    else:
        reports_to_process = ["aib", "bbva", "bpce"]
    
    print(f"Reports to process: {', '.join(r.upper() for r in reports_to_process)}")
    
    # Process reports
    all_results = []
    
    for report_key in reports_to_process:
        try:
            results = process_report(report_key)
            all_results.extend(results)
            
            # Save incrementally after each report
            save_results(all_results, REPORTS[report_key]["company"])
            
        except Exception as e:
            print(f"    Error: {e}")
            traceback.print_exc()
        
        # Memory cleanup between reports
        gc.collect()
        time.sleep(1)
    
    # Final summary
    print("\n" + "="*60)
    print("EXTRACTION COMPLETE")
    print("="*60)
    print(f"Total indicators extracted: {len(all_results)}")
    print(f"Results saved to: {OUTPUT_DIR}/")
    
    # Show summary by company
    if all_results:
        df = pd.DataFrame(all_results)
        print("\nSummary by company:")
        summary = df.groupby("company").agg({
            "indicator_id": "count",
            "confidence": "mean"
        }).rename(columns={"indicator_id": "count", "confidence": "avg_confidence"})
        print(summary)
        
        # Show extraction stats
        disclosed = df[df["value"] != "Not Disclosed"]["value"].count()
        total = len(df)
        print(f"\nDisclosed values: {disclosed}/{total} ({100*disclosed/total:.1f}%)")


if __name__ == "__main__":
    main()
