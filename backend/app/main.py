from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers import interactions

app = FastAPI(
    title="HCP CRM - Log Interaction API",
    description="AI-first CRM for Healthcare Professional interactions using LangGraph + Groq",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(interactions.router)


@app.on_event("startup")
def on_startup():
    init_db()
    _seed_sample_data()


def _seed_sample_data():
    from app.database import SessionLocal, HCP

    db = SessionLocal()
    try:
        if db.query(HCP).count() == 0:
            sample_hcps = [
                HCP(
                    name="Dr. Sarah Chen",
                    specialty="Oncology",
                    institution="Memorial Cancer Center",
                    npi="1234567890",
                    email="s.chen@memorialcancer.org",
                    phone="555-0101",
                    territory="Northeast",
                ),
                HCP(
                    name="Dr. James Rodriguez",
                    specialty="Cardiology",
                    institution="Heart & Vascular Institute",
                    npi="2345678901",
                    email="j.rodriguez@hvi.org",
                    phone="555-0102",
                    territory="Midwest",
                ),
                HCP(
                    name="Dr. Emily Watson",
                    specialty="Neurology",
                    institution="Neuroscience Research Hospital",
                    npi="3456789012",
                    email="e.watson@nrh.edu",
                    phone="555-0103",
                    territory="West Coast",
                ),
                HCP(
                    name="Dr. Michael Park",
                    specialty="Endocrinology",
                    institution="Diabetes Care Center",
                    npi="4567890123",
                    email="m.park@dccare.org",
                    phone="555-0104",
                    territory="Southeast",
                ),
                HCP(
                    name="Dr. Lisa Thompson",
                    specialty="Immunology",
                    institution="Autoimmune Research Clinic",
                    npi="5678901234",
                    email="l.thompson@arc.org",
                    phone="555-0105",
                    territory="Northeast",
                ),
            ]
            db.add_all(sample_hcps)
            db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "model": settings.groq_model}
