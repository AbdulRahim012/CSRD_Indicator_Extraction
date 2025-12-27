-- CSRD Sustainability Indicator Extraction Database Schema
-- ============================================================
-- This file documents the database schema used by the extraction pipeline.
-- The schema is automatically created when running the pipeline.
--
-- Database: output/extractions.sqlite
-- Table: extractions

CREATE TABLE IF NOT EXISTS extractions (
    -- Primary identifier fields
    indicator_id TEXT NOT NULL,           -- Unique indicator identifier (e.g., 'env_scope1', 'soc_employees')
    company TEXT NOT NULL,                 -- Company name (e.g., 'AIB', 'BBVA', 'BPCE')
    report_year INTEGER NOT NULL,          -- Report year (e.g., 2024)
    
    -- Extracted data
    value TEXT,                            -- Extracted value (as string, can be number or "Not Disclosed")
    unit TEXT,                             -- Unit of measurement (e.g., 'tCO2e', '%', 'FTE', 'hours')
    
    -- Quality metrics
    confidence REAL NOT NULL,              -- Confidence score (0.0 to 1.0)
    
    -- Source information
    source_page INTEGER,                    -- Page number where value was found
    source_section TEXT,                    -- Section or table name where value was found
    notes TEXT,                            -- Additional notes about the extraction
    
    -- Composite primary key
    PRIMARY KEY (indicator_id, company, report_year)
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_company ON extractions(company);
CREATE INDEX IF NOT EXISTS idx_indicator ON extractions(indicator_id);
CREATE INDEX IF NOT EXISTS idx_year ON extractions(report_year);
CREATE INDEX IF NOT EXISTS idx_confidence ON extractions(confidence);

-- Example queries:
-- 
-- Get all indicators for a specific company:
-- SELECT * FROM extractions WHERE company = 'AIB' ORDER BY indicator_id;
--
-- Get all values for a specific indicator across all companies:
-- SELECT company, value, unit, confidence, source_page FROM extractions 
-- WHERE indicator_id = 'env_scope1' ORDER BY company;
--
-- Get high-confidence extractions (confidence >= 0.8):
-- SELECT * FROM extractions WHERE confidence >= 0.8 ORDER BY company, indicator_id;
--
-- Get all "Not Disclosed" values:
-- SELECT company, indicator_id, notes FROM extractions 
-- WHERE value = 'Not Disclosed' ORDER BY company, indicator_id;

