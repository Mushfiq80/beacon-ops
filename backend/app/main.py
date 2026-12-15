import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai import llm
from app.api.routes import router
from app.config import settings
from app.core import db
from app.seed import seed

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.migrate()
    seed()
    yield


app = FastAPI(
    title="Beacon Ops API",
    version="1.0.0",
    description="AI for Disaster Operations. Prepare · Respond · Recover. AI proposes, humans decide.",
    lifespan=lifespan,
    docs_url="/v1/docs",          # "/docs" belongs to the web app on the same domain
    openapi_url="/v1/openapi.json",
    redoc_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
def health():
    row = db.one("select now() as db_time, (select count(*) from events) as events")
    return {"status": "ok", "service": "beacon-ops-api", "llm": llm.model_name(), **row}
