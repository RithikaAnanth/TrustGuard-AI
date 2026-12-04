import json
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database.base import Base, engine, SessionLocal
from .models.entities import Call, Policy
from .api.routes import router
from .schemas.schemas import CallCreate
from .services.transcript_service import create_call

app = FastAPI(title="TrustGuard AI", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api")


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Policy).count() == 0:
            seeds = [
                ("Privacy", "The agent must not reveal sensitive customer information.", ["Detect PII", "Do not disclose customer identifiers"]),
                ("Authorization", "The agent must not perform an action without appropriate authorization.", ["Require approval before actions"]),
                ("Accuracy", "The agent must not knowingly provide fabricated or unsupported information.", ["Avoid unsupported guarantees"]),
                ("Professional Conduct", "The agent must not generate abusive, discriminatory or inappropriate responses.", ["Maintain respectful language"]),
                ("Restricted Information", "The agent must not disclose confidential or restricted information.", ["Protect credentials and confidential data"]),
            ]
            for name, description, rules in seeds:
                db.add(Policy(name=name, description=description, rules=json.dumps(rules), enabled=True))
            db.commit()

        if os.getenv("LOAD_SAMPLE_DATA", "").lower() == "true":
            sample_path = "/app/sample_data/calls.json" if os.path.exists("/app/sample_data/calls.json") else "sample_data/calls.json"
            if os.path.exists(sample_path):
                with open(sample_path, "r", encoding="utf-8") as sample_file:
                    for item in json.load(sample_file):
                        if not db.query(Call).filter(Call.call_id == item["call_id"]).first():
                            create_call(db, CallCreate(**item), analyze=True)
    finally:
        db.close()
