from typing import Any, Generic, List, Optional, TypeVar
from pydantic import BaseModel, ConfigDict
from backend.app.models.timetable import ConflictCategory

T = TypeVar("T")


class DiagnosticError(BaseModel):
    row_number: Optional[int] = None
    field: Optional[str] = None
    category: ConflictCategory = ConflictCategory.F
    message: str


class ServiceResult(BaseModel, Generic[T]):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    success: bool
    data: Optional[T] = None
    errors: List[DiagnosticError] = []
    metadata: dict[str, Any] = {}

