import uuid
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class GoogleSheetsConfigStatus(BaseModel):
    configured: bool
    spreadsheet_id: Optional[str] = None
    worksheet_name: Optional[str] = None
    auth_type: Optional[str] = None
    message: str


class GoogleSheetsPreviewRequest(BaseModel):
    spreadsheet_id: Optional[str] = None
    worksheet_name: Optional[str] = None


class GoogleSheetsPreviewResponse(BaseModel):
    total_rows: int = 0
    valid_count: int = 0
    rows_to_create: int = 0
    rows_to_update: int = 0
    duplicate_registration_numbers: List[str] = Field(default_factory=list)
    validation_errors: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    sample_rows: List[Dict[str, Any]] = Field(default_factory=list)


class GoogleSheetsSyncRequest(BaseModel):
    spreadsheet_id: Optional[str] = None
    worksheet_name: Optional[str] = None


class GoogleSheetsSyncResponse(BaseModel):
    success: bool
    records_inserted: int = 0
    records_updated: int = 0
    total_processed: int = 0
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    message: str

