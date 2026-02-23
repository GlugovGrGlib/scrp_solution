"""Pydantic schemas for API request/response models."""

from typing import Any

from pydantic import BaseModel

# --- Request Models ---


class ItemCreate(BaseModel):
    """Schema for creating a content item."""

    source_url: str = ""
    audio_url: str | None = None
    type: str = "video"


class CampaignCreate(BaseModel):
    """Schema for creating a campaign."""

    name: str
    items: list[ItemCreate] = []


# --- Response Models ---


class ItemResponse(BaseModel):
    """Schema for content item in responses."""

    id: str
    campaign_id: str
    source_url: str
    type: str
    status: str
    audio_url: str | None = None
    created_at: str
    result: dict[str, Any] | None = None

    model_config = {"extra": "allow"}


class CampaignResponse(BaseModel):
    """Schema for campaign in responses."""

    id: str
    name: str
    status: str
    created_at: str
    items: list[ItemResponse] = []

    model_config = {"extra": "allow"}


class CampaignCreateResponse(BaseModel):
    """Schema for campaign creation response."""

    campaign_id: str
    name: str
    status: str
    items: list[dict[str, Any]]


class HealthResponse(BaseModel):
    """Schema for health check response."""

    status: str
