from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.upload import router as upload_router
from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.auth import router as auth_router


# Initialize FastAPI
app = FastAPI(
    title="PdfTalks",
    description="""
    PdfTalks is an AI-powered PDF Question Answering Platform.

    Upload your PDF documents and interact with them
    using Retrieval-Augmented Generation (RAG).
    """,
    version="2.0.0"
)


# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(upload_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(documents_router, prefix="/api")
app.include_router(auth_router, prefix="/api")


# Home endpoint
@app.get("/")
def home():
    return {
        "app": "PdfTalks",
        "message": "Welcome to PdfTalks!",
        "status": "Running"
    }


# Health check endpoint
@app.get("/api/health")
def health_check():
    return {"status": "healthy"}