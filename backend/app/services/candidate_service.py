import asyncio
import json
from sqlalchemy import or_, func
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException
from ..models import Candidate, Score, User, UserRole, utcnow
from ..schemas import CandidateCreate, CandidateUpdate, ScoreCreate

VALID_STATUSES = {"new", "reviewed", "hired", "rejected", "archived"}

def serialize_skills(raw: str) -> list[str]:
    try:
        value = json.loads(raw or "[]")
        return value if isinstance(value, list) else []
    except json.JSONDecodeError:
        return []

def candidate_to_list_item(candidate: Candidate):
    return {
        "id": candidate.id,
        "name": candidate.name,
        "email": candidate.email,
        "role_applied": candidate.role_applied,
        "status": candidate.status,
        "skills": serialize_skills(candidate.skills),
        "created_at": candidate.created_at,
    }

def score_to_out(score: Score):
    return {
        "id": score.id,
        "candidate_id": score.candidate_id,
        "category": score.category,
        "score": score.score,
        "reviewer_id": score.reviewer_id,
        "reviewer_email": score.reviewer.email if score.reviewer else None,
        "note": score.note,
        "created_at": score.created_at,
    }

def candidate_to_detail(candidate: Candidate, user: User):
    scores = candidate.scores
    if user.role != UserRole.admin.value:
        scores = [s for s in scores if s.reviewer_id == user.id]
    data = candidate_to_list_item(candidate)
    data["internal_notes"] = candidate.internal_notes if user.role == UserRole.admin.value else None
    data["ai_summary"] = candidate.ai_summary
    data["scores"] = [score_to_out(s) for s in sorted(scores, key=lambda x: x.created_at, reverse=True)]
    return data

def list_candidates(db: Session, status: str | None, role_applied: str | None, skill: str | None, keyword: str | None, offset: int, limit: int):
    query = db.query(Candidate).filter(Candidate.deleted_at.is_(None), Candidate.status != "archived")
    if status:
        query = query.filter(Candidate.status == status)
    if role_applied:
        query = query.filter(func.lower(Candidate.role_applied) == role_applied.lower())
    if skill:
        query = query.filter(func.lower(Candidate.skills).like(f"%{skill.lower()}%"))
    if keyword:
        like = f"%{keyword.lower()}%"
        query = query.filter(or_(func.lower(Candidate.name).like(like), func.lower(Candidate.email).like(like), func.lower(Candidate.role_applied).like(like)))
    total = query.count()
    items = query.order_by(Candidate.created_at.desc()).offset(offset).limit(limit).all()
    return total, [candidate_to_list_item(c) for c in items]

def get_candidate_or_404(db: Session, candidate_id: int) -> Candidate:
    candidate = db.query(Candidate).options(joinedload(Candidate.scores).joinedload(Score.reviewer)).filter(Candidate.id == candidate_id, Candidate.deleted_at.is_(None)).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate

def create_candidate(db: Session, payload: CandidateCreate) -> Candidate:
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid candidate status")
    candidate = Candidate(
        name=payload.name.strip(),
        email=str(payload.email).lower(),
        role_applied=payload.role_applied.strip(),
        status=payload.status,
        skills=json.dumps(payload.skills),
        internal_notes=payload.internal_notes,
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate

def add_score(db: Session, candidate_id: int, payload: ScoreCreate, reviewer: User) -> Score:
    candidate = get_candidate_or_404(db, candidate_id)
    score = Score(candidate_id=candidate.id, category=payload.category.strip(), score=payload.score, reviewer_id=reviewer.id, note=payload.note)
    db.add(score)
    if candidate.status == "new":
        candidate.status = "reviewed"
    db.commit()
    db.refresh(score)
    return score

def update_candidate_admin(db: Session, candidate_id: int, payload: CandidateUpdate) -> Candidate:
    candidate = get_candidate_or_404(db, candidate_id)
    if payload.status is not None:
        if payload.status not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail="Invalid candidate status")
        candidate.status = payload.status
        if payload.status == "archived":
            candidate.deleted_at = utcnow()
    if payload.internal_notes is not None:
        candidate.internal_notes = payload.internal_notes
    db.commit()
    db.refresh(candidate)
    return candidate

async def generate_mock_summary(db: Session, candidate_id: int) -> str:
    candidate = get_candidate_or_404(db, candidate_id)
    await asyncio.sleep(2)
    visible_scores = candidate.scores
    avg = round(sum(s.score for s in visible_scores) / len(visible_scores), 2) if visible_scores else "not scored yet"
    skills = ", ".join(serialize_skills(candidate.skills)) or "no listed skills"
    summary = f"{candidate.name} applied for {candidate.role_applied}. Skills include {skills}. Current average assessment score is {avg}. Recommended next step: review category notes and compare against role expectations."
    candidate.ai_summary = summary
    db.commit()
    return summary
