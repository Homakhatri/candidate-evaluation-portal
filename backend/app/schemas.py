from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

class UserOut(BaseModel):
    id: int
    email: EmailStr
    role: str
    class Config:
        from_attributes = True

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class ScoreCreate(BaseModel):
    category: str = Field(min_length=2, max_length=120)
    score: int = Field(ge=1, le=5)
    note: Optional[str] = None

class ScoreOut(BaseModel):
    id: int
    candidate_id: int
    category: str
    score: int
    reviewer_id: int
    reviewer_email: Optional[str] = None
    note: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

class CandidateCreate(BaseModel):
    name: str
    email: EmailStr
    role_applied: str
    status: str = "new"
    skills: list[str] = []
    internal_notes: Optional[str] = None

class CandidateUpdate(BaseModel):
    internal_notes: Optional[str] = None
    status: Optional[str] = None

class CandidateListItem(BaseModel):
    id: int
    name: str
    email: EmailStr
    role_applied: str
    status: str
    skills: list[str]
    created_at: datetime

class CandidateListResponse(BaseModel):
    total: int
    offset: int
    limit: int
    items: list[CandidateListItem]

class CandidateDetail(CandidateListItem):
    internal_notes: Optional[str] = None
    ai_summary: Optional[str] = None
    scores: list[ScoreOut] = []
