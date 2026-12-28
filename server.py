from contextlib import asynccontextmanager

from fastapi import FastAPI, Query

from search.retrieval import TranscriptSearch


search_engine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global search_engine
    search_engine = TranscriptSearch()
    yield


app = FastAPI(
    title="TDS Video Moment Finder",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {
        "ok": True,
        "videos_indexed": len(search_engine.videos),
        "segments_indexed": len(search_engine.metadata),
    }


@app.get("/search")
def search(
    q: str = Query(..., min_length=2, max_length=500),
    limit: int = Query(default=5, ge=1, le=5),
):
    results = search_engine.search(q, limit=limit)

    return {
        "question": q,
        "links": [item["url"] for item in results],
        "results": results,
    }


@app.get("/SKILL.md", response_class=None)
def skill():
    from fastapi.responses import PlainTextResponse
    from pathlib import Path

    content = (
        Path(__file__).resolve().parent / "SKILL.md"
    ).read_text(encoding="utf-8")

    return PlainTextResponse(content)