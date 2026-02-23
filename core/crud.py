"""CRUD operations for database models.

Note: These functions do NOT commit transactions. The caller is responsible
for committing or rolling back the session to maintain transaction boundaries.
"""

import uuid

from sqlalchemy.orm import Session

from core.models import Campaign, ContentItem, Failure


def create_campaign(session: Session, name: str) -> Campaign:
    """Create a new campaign. Does not commit - caller must commit."""
    campaign = Campaign(id=str(uuid.uuid4()), name=name)
    session.add(campaign)
    session.flush()
    return campaign


def get_campaign(session: Session, campaign_id: str) -> Campaign | None:
    """Get a campaign by ID."""
    return session.get(Campaign, campaign_id)


def update_campaign_status(session: Session, campaign_id: str, status: str) -> None:
    """Update campaign status. Does not commit - caller must commit."""
    campaign = session.get(Campaign, campaign_id)
    if campaign:
        campaign.status = status
        session.flush()


def create_item(
    session: Session,
    campaign_id: str,
    source_url: str,
    item_type: str = "video",
    audio_url: str | None = None,
) -> ContentItem:
    """Create a new content item. Does not commit - caller must commit."""
    item = ContentItem(
        id=str(uuid.uuid4()),
        campaign_id=campaign_id,
        source_url=source_url,
        type=item_type,
        audio_url=audio_url,
    )
    session.add(item)
    session.flush()
    return item


def get_item(session: Session, item_id: str) -> ContentItem | None:
    """Get a content item by ID."""
    return session.get(ContentItem, item_id)


def get_campaign_items(session: Session, campaign_id: str) -> list[ContentItem]:
    """Get all content items for a campaign."""
    return list(
        session.query(ContentItem).filter(ContentItem.campaign_id == campaign_id)
    )


def update_item_status(session: Session, item_id: str, status: str) -> None:
    """Update content item status. Does not commit - caller must commit."""
    item = session.get(ContentItem, item_id)
    if item:
        item.status = status
        session.flush()


def create_failure(
    session: Session,
    item_id: str,
    campaign_id: str,
    stage: str,
    error: str,
    message: str,
) -> Failure:
    """Create a failure record. Does not commit - caller must commit."""
    failure = Failure(
        id=str(uuid.uuid4()),
        item_id=item_id,
        campaign_id=campaign_id,
        stage=stage,
        error=error,
        message=message,
    )
    session.add(failure)
    session.flush()
    return failure
