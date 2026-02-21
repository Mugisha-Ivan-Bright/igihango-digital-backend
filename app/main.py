from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from .database import engine
from . import models
from .config import settings
from .routers import auth, sectors, imihigo, tasks, evidence, messages, notifications

# Create all database tables
models.Base.metadata.create_all(bind=engine)

# Create upload directories
os.makedirs(os.path.join(settings.UPLOAD_DIR, "voice"), exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "evidence"), exist_ok=True)

app = FastAPI(
    title="IgiHango Digital API",
    description="Backend API for the IgiHango Imihigo Performance Management System",
    version="1.0.0",
)

# CORS - allow Flutter web + mobile
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded files (voice notes + evidence)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Register routers
app.include_router(auth.router)
app.include_router(sectors.router)
app.include_router(imihigo.router)
app.include_router(tasks.router)
app.include_router(evidence.router)
app.include_router(messages.router)
app.include_router(notifications.router)


@app.get("/")
def root():
    return {"status": "IgiHango API running", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}
