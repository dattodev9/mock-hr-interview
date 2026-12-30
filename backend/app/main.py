from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.config import settings
from backend.app.database import create_db_and_tables

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure database tables exist
    create_db_and_tables()
    # Ensure upload directory exists
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (settings.UPLOAD_DIR / "audio").mkdir(parents=True, exist_ok=True)
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Include API Routers
from backend.app.routers.candidate import router as candidate_router
from backend.app.routers.hr import auth_router, router as hr_router

app.include_router(candidate_router)
app.include_router(auth_router)
app.include_router(hr_router)

@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}

@app.get("/", tags=["System"])
def root():
    return {
        "message": "Mock HR Interview API",
        "docs": "/docs",
    }
