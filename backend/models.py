from pydantic import BaseModel
from typing import Optional

class CaseCreate(BaseModel):
    case_number: str
    country: Optional[str] = None
    case_type: Optional[str] = None
    case_state: Optional[str] = "Active"

class PatentCreate(BaseModel):
    case_number: str   # user provides case_number, not case_id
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
    case_number: str
    trademark_name: Optional[str] = None
    application_number: Optional[str] = None
    status: Optional[str] = "Pending"
    registration_number: Optional[str] = None
    filing_date: Optional[str] = None  # YYYY-MM-DD
    registration_date: Optional[str] = None
    next_renewal_deadline: Optional[str] = None
    trademark_image: Optional[str] = None

class InventorCreate(BaseModel):
    inventor_name: str
    is_active: Optional[bool] = True

class PatentInventorCreate(BaseModel):
    patent_id: int
    inventor_id: int
    is_lead_inventor: Optional[bool] = False
    inventor_order: Optional[int] = 1

class PublicationCreate(BaseModel):
    patent_number: str
    publication_number: Optional[str] = None
    publication_date: Optional[str] = None
    publication_type: Optional[str] = None

class StatusUpdateRequest(BaseModel):
    type: str  # "case" or "patent"
    number: str  # case_number or patent_number
    status: str  # new status

