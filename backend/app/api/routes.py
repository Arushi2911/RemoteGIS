
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.app.generation.rag_pipeline import GISRAGPipeline


pipeline = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline

    pipeline = GISRAGPipeline()
    yield
    pipeline = None


app = FastAPI(
    title="RemoteGIS API",
    description="Hybrid RAG and SQL-based GIS analysis",
    version="1.0.0",
    lifespan=lifespan,
)


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)
    theme: str | None = None
    state: str | None = None
    year: str | None = None


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "RemoteGIS",
    }


@app.post("/ask")
def ask(request: QuestionRequest):
    if pipeline is None:
        raise HTTPException(
            status_code=503,
            detail="RemoteGIS is still initializing.",
        )

    try:
        result = pipeline.answer(
            question=request.question,
            theme=request.theme,
            state=request.state,
            year=request.year,
        )

        return result

    except Exception as exc:
        print(f"RemoteGIS API error: {exc}")
        raise HTTPException(
            status_code=500,
            detail="Unable to process the question.",
        )
