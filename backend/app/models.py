from datetime import datetime, timezone
from enum import Enum
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, Index
from sqlalchemy.orm import relationship
from .database import Base

class CandidateStatus(str, Enum):
    new = "new"
    reviewed = "reviewed"
    hired = "hired"
    rejected = "rejected"
    archived = "archived"

class UserRole(str, Enum):
    reviewer = "reviewer"
    admin = "admin"

def utcnow():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default=UserRole.reviewer.value)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    role_applied = Column(String(120), nullable=False, index=True)
    status = Column(String(30), nullable=False, default=CandidateStatus.new.value, index=True)
    skills = Column(Text, nullable=False, default="[]")
    internal_notes = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    scores = relationship("Score", back_populates="candidate", cascade="all, delete-orphan")

class Score(Base):
    __tablename__ = "scores"
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False, index=True)
    category = Column(String(120), nullable=False)
    score = Column(Integer, nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    candidate = relationship("Candidate", back_populates="scores")
    reviewer = relationship("User")

Index("ix_candidates_status_role", Candidate.status, Candidate.role_applied)
Index("ix_scores_candidate_reviewer", Score.candidate_id, Score.reviewer_id)
