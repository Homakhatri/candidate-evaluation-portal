import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET_KEY"] = "test-secret"

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.main import app

@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c

def login(client, email, password="Password123!"):
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]

def test_admin_can_create_and_list_candidate(client):
    token = login(client, "admin@techkraft.com")
    res = client.post("/candidates", headers={"Authorization": f"Bearer {token}"}, json={
        "name": "Test Candidate",
        "email": "test.candidate@example.com",
        "role_applied": "Full Stack Engineer",
        "skills": ["React", "FastAPI"]
    })
    assert res.status_code == 201, res.text
    assert res.json()["name"] == "Test Candidate"
    list_res = client.get("/candidates?keyword=Test&limit=5", headers={"Authorization": f"Bearer {token}"})
    assert list_res.status_code == 200
    assert list_res.json()["total"] >= 1

def test_reviewer_cannot_see_other_reviewers_scores(client):
    admin_token = login(client, "admin@techkraft.com")
    reg = client.post("/auth/register", json={"email": "second.reviewer@example.com", "password": "Password123!"})
    assert reg.status_code == 201
    reviewer_one = login(client, "reviewer@techkraft.com")
    reviewer_two = login(client, "second.reviewer@example.com")
    create = client.post("/candidates", headers={"Authorization": f"Bearer {admin_token}"}, json={
        "name": "Private Score Candidate",
        "email": "private.score@example.com",
        "role_applied": "Backend Engineer",
        "skills": ["Python"]
    })
    candidate_id = create.json()["id"]
    score = client.post(f"/candidates/{candidate_id}/scores", headers={"Authorization": f"Bearer {reviewer_one}"}, json={"category": "Technical", "score": 5, "note": "Great"})
    assert score.status_code == 201
    detail = client.get(f"/candidates/{candidate_id}", headers={"Authorization": f"Bearer {reviewer_two}"})
    assert detail.status_code == 200
    assert detail.json()["scores"] == []

def test_registration_ignores_role_from_client(client):
    res = client.post("/auth/register", json={"email": "role.spoof@example.com", "password": "Password123!", "role": "admin"})
    assert res.status_code == 201
    assert res.json()["role"] == "reviewer"
