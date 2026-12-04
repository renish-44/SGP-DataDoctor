from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel


class ReportGenerateRequest(BaseModel):
    format: Literal["html", "pdf", "cleaned_csv", "cleaned_xlsx"] = "html"
    include_ai: bool = False


class ReportMetadata(BaseModel):
    id: str
    dataset_id: str
    dataset_name: str
    format: str
    filename: str
    file_size_bytes: int
    created_at: datetime
    quality_score: Optional[float] = None
