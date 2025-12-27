from typing import Optional, Union

from pydantic import BaseModel, Field


class ExtractionResult(BaseModel):
    indicator_id: str
    company: str
    report_year: int
    value: Optional[Union[str, float, int]] = Field(default=None)
    unit: Optional[str] = Field(default=None)
    confidence: float
    source_page: Optional[int] = Field(default=None)
    source_section: Optional[str] = Field(default=None)
    notes: Optional[str] = Field(default=None)

