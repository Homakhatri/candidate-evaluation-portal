import asyncio
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User
from ..auth import get_current_user, require_admin
from ..schemas import CandidateCreate, CandidateDetail, CandidateListResponse, CandidateUpdate, ScoreCreate, ScoreOut
from ..services.candidate_service import (
    add_score,
    candidate_to_detail,
    candidate_to_list_item,
    create_candidate,
    generate_mock_summary,
    get_candidate_or_404,
    list_candidates,
    score_to_out,
    update_candidate_admin,
)

router = APIRouter(prefix="/candidates", tags=["candidates"])

@router.get("", response_model=CandidateListResponse)
def candidates(
    status: str | None = None,
    role_applied: str | None = None,
    skill: str | None = None,
    keyword: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    total, items = list_candidates(db, status, role_applied, skill, keyword, offset, limit)
    return {"total": total, "offset": offset, "limit": limit, "items": items}

@router.post("", response_model=CandidateDetail, status_code=201)
def create(payload: CandidateCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    candidate = create_candidate(db, payload)
    candidate = get_candidate_or_404(db, candidate.id)
    return candidate_to_detail(candidate, admin)

@router.get("/{candidate_id}", response_model=CandidateDetail)
def detail(candidate_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    candidate = get_candidate_or_404(db, candidate_id)
    return candidate_to_detail(candidate, user)

@router.patch("/{candidate_id}", response_model=CandidateDetail)
def update(candidate_id: int, payload: CandidateUpdate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    candidate = update_candidate_admin(db, candidate_id, payload)
    candidate = get_candidate_or_404(db, candidate.id)
    return candidate_to_detail(candidate, admin)

@router.post("/{candidate_id}/scores", response_model=ScoreOut, status_code=201)
def score(candidate_id: int, payload: ScoreCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    score = add_score(db, candidate_id, payload, user)
    return score_to_out(score)

@router.post("/{candidate_id}/summary")
async def summary(candidate_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    text = await generate_mock_summary(db, candidate_id)
    return {"summary": text}

@router.get("/{candidate_id}/stream")
async def stream(candidate_id: int, _: User = Depends(get_current_user)):
    async def events():
        for i in range(3):
            await asyncio.sleep(1)
            yield f"event: score_update\ndata: candidate {candidate_id} heartbeat {i + 1}\n\n"
    return StreamingResponse(events(), media_type="text/event-stream")
