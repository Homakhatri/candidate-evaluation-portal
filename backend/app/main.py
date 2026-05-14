import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine, SessionLocal
from .models import Candidate, User, UserRole
from .auth import hash_password
from .routers import auth, candidates

app = FastAPI(title="TechKraft Candidate Review Dashboard")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(candidates.router)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    seed_demo_data()

@app.get("/health")
def health():
    return {"status": "ok"}

def seed_demo_data():
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.email == "admin@techkraft.com").first():
            db.add(User(email="admin@techkraft.com", hashed_password=hash_password("Password123!"), role=UserRole.admin.value))
        if not db.query(User).filter(User.email == "reviewer@techkraft.com").first():
            db.add(User(email="reviewer@techkraft.com", hashed_password=hash_password("Password123!"), role=UserRole.reviewer.value))
        if db.query(Candidate).count() == 0:
            db.add_all([
                Candidate(name="Asha Sharma", email="asha@example.com", role_applied="Frontend Engineer", status="new", skills=json.dumps(["React", "TypeScript", "CSS"]), internal_notes="Strong UI portfolio."),
                Candidate(name="Bikash Rai", email="bikash@example.com", role_applied="Backend Engineer", status="reviewed", skills=json.dumps(["Python", "FastAPI", "PostgreSQL"]), internal_notes="Needs system design follow-up."),
                Candidate(name="Mina Gurung", email="mina@example.com", role_applied="Full Stack Engineer", status="new", skills=json.dumps(["React", "Python", "Docker"]), internal_notes="Good internal tools experience."),
            ])
        db.commit()
    finally:
        db.close()
