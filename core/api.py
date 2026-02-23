"""FastAPI application."""

import logging
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException

from core.cache import create_cache
from core.crud import (
    create_campaign,
    create_item,
    get_campaign,
    get_campaign_items,
)
from core.db import init_db
from core.deps import SessionDep
from core.invoker import invoke_stt
from core.schemas import (
    CampaignCreate,
    CampaignCreateResponse,
    CampaignResponse,
    HealthResponse,
    ItemResponse,
)
from core.utils import to_dict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    init_db()
    yield


app = FastAPI(title="Media Scraper API", lifespan=lifespan)


@app.post("/campaigns", response_model=CampaignCreateResponse)
def create_campaign_endpoint(
    data: CampaignCreate,
    session: SessionDep,
    background_tasks: BackgroundTasks,
) -> CampaignCreateResponse:
    """Create a new campaign and trigger STT processing for items with audio."""
    campaign = create_campaign(session, data.name)

    items = []
    items_with_audio: list[tuple[str, str]] = []
    for item_data in data.items:
        item = create_item(
            session,
            campaign.id,
            item_data.source_url,
            item_data.type,
            item_data.audio_url,
        )
        items.append(to_dict(item))
        if item_data.audio_url:
            items_with_audio.append((campaign.id, item.id))

    session.commit()

    logger.info("Created campaign %s with %d items", campaign.id, len(items))

    for campaign_id, item_id in items_with_audio:
        logger.info("Scheduling STT for item %s", item_id)
        background_tasks.add_task(invoke_stt, campaign_id, item_id)

    return CampaignCreateResponse(
        campaign_id=campaign.id,
        name=campaign.name,
        status=campaign.status,
        items=items,
    )


@app.get("/campaigns/{campaign_id}", response_model=CampaignResponse)
def get_campaign_endpoint(
    campaign_id: str,
    session: SessionDep,
) -> CampaignResponse:
    """Get campaign with items and transcription results."""
    campaign = get_campaign(session, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    cache = create_cache()
    items = get_campaign_items(session, campaign_id)

    items_with_results = []
    for item in items:
        item_dict = to_dict(item)
        if cache and item.status == "completed":
            result = cache.get(f"stt:result:{item.id}")
            if result:
                item_dict["result"] = result
        items_with_results.append(ItemResponse(**item_dict))

    campaign_dict = to_dict(campaign)
    return CampaignResponse(**campaign_dict, items=items_with_results)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(status="ok")


def run() -> None:
    """Run the development server."""
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=5000)


if __name__ == "__main__":
    run()
