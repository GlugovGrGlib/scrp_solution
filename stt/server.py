"""FastAPI server for STT service (local development)."""

import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from core.db import init_db
from stt.handler import handler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class InvokeRequest(BaseModel):
    campaign_id: str
    item_id: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    init_db()
    yield


app = FastAPI(title="STT Service", lifespan=lifespan)


@app.post("/invoke")
def invoke(data: InvokeRequest) -> JSONResponse:
    """Invoke STT handler via HTTP."""
    result = handler(data.model_dump(), None)
    return JSONResponse(
        content=json.loads(result["body"]),
        status_code=result["statusCode"],
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


def run() -> None:
    """Run the development server."""
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=5001)


if __name__ == "__main__":
    run()
