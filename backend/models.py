from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated, Literal, Optional

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class CaseCreate(BaseModel):
    case_number: NonBlank
    country: Optional[str] = None
    case_type: Optional[str] = None
    case_state: Optional[str] = "Active"

class PatentCreate(BaseModel):
    case_number: NonBlank   # user provides case_number, not case_id
    sub_case: Optional[str] = None
    status: Optional[str] = "Pending"
    assignee: Optional[str] = None
    patent_number: Optional[str] = None
    application_number: Optional[str] = None
    patent_name: Optional[str] = None
    filing_date: Optional[str] = None       # YYYY-MM-DD
    issue_date: Optional[str] = None
    expiration_date: Optional[str] = None
    priority_date: Optional[str] = None
    due_date: Optional[str] = None
    notes: Optional[str] = None
    publication_date: Optional[str] = None

class TrademarkCreate(BaseModel):
    case_number: NonBlank
    trademark_name: Optional[str] = None
    application_number: Optional[str] = None
    status: Optional[str] = "Pending"
    registration_number: Optional[str] = None
    filing_date: Optional[str] = None  # YYYY-MM-DD
    registration_date: Optional[str] = None
    next_renewal_deadline: Optional[str] = None
    trademark_image: Optional[str] = None

class InventorCreate(BaseModel):
    inventor_name: NonBlank
    email: Optional[str] = None
    is_active: bool = True

class PatentInventorCreate(BaseModel):
    patent_id: int
    inventor_id: int
    is_lead_inventor: bool = False
    inventor_order: int = Field(default=1, ge=1)

class InventorEntry(InventorCreate):
    is_lead_inventor: bool = False


class PatentInventorsCreate(BaseModel):
    patent_id: int
    inventors: list[InventorEntry] = Field(min_length=1)


class PublicationCreate(BaseModel):
    patent_number: NonBlank | None = None
    patent_id: int | None = None
    publication_number: NonBlank | None = None
    publication_date: Optional[str] = None
    publication_type: Optional[str] = None


class StatusUpdateRequest(BaseModel):
    type: Literal["case", "patent", "patent_id"]
    number: NonBlank
    status: NonBlank
