"""AWS Lambda handler for STT service."""

import logging
from typing import Any

from core.cache import create_cache
from core.crud import create_failure, get_item, update_item_status
from core.deps import get_db_context
from core.utils import lambda_response
from stt.service import TranscriptionError, TranscriptionService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_service: TranscriptionService | None = None


def get_service() -> TranscriptionService:
    """Get or create service instance."""
    global _service
    if _service is None:
        _service = TranscriptionService()
    return _service


def handler(event: dict[str, Any], _context: Any) -> dict[str, Any]:
    """
    Lambda handler for audio transcription.

    Expected event format (e.g., from Step Functions):
    {
        "campaign_id": "uuid",
        "item_id": "uuid"
    }

    Returns:
        Lambda response with statusCode and body
    """
    campaign_id = event.get("campaign_id")
    item_id = event.get("item_id")

    if not campaign_id or not item_id:
        return _error_response(400, "INVALID_INPUT", "campaign_id and item_id required")

    with get_db_context() as session:
        item = get_item(session, item_id)
        if not item:
            return _error_response(404, "ITEM_NOT_FOUND", f"Item {item_id} not found")

        if item.campaign_id != campaign_id:
            return _error_response(400, "INVALID_INPUT", "Item does not belong to campaign")

        if not item.audio_url:
            _log_failure(session, item_id, campaign_id, "NO_AUDIO_URL", "Item has no audio_url set")
            update_item_status(session, item_id, "failed")
            return _error_response(422, "NO_AUDIO_URL", "Item has no audio_url set")

        update_item_status(session, item_id, "processing")
        audio_url = item.audio_url

    try:
        service = get_service()
        result = service.transcribe(audio_url)

        cache = create_cache()
        if cache:
            cache.set(f"stt:result:{item_id}", result.to_dict())

        with get_db_context() as session:
            update_item_status(session, item_id, "completed")

        logger.info("Transcription completed for item %s", item_id)

        return lambda_response(
            {
                "item_id": item_id,
                "campaign_id": campaign_id,
                "status": "completed",
                "duration_ms": result.duration_ms,
                "confidence": result.confidence,
            }
        )

    except TranscriptionError as e:
        logger.error("Transcription failed for item %s: %s", item_id, e)
        with get_db_context() as session:
            _log_failure(session, item_id, campaign_id, e.error_code, str(e))
            update_item_status(session, item_id, "failed")
        return _error_response(422, e.error_code, str(e), item_id, campaign_id)

    except Exception as e:
        logger.exception("Unexpected error for item %s", item_id)
        with get_db_context() as session:
            _log_failure(session, item_id, campaign_id, "INTERNAL_ERROR", str(e))
            update_item_status(session, item_id, "failed")
        return _error_response(500, "INTERNAL_ERROR", str(e), item_id)


def _error_response(
    status: int,
    error: str,
    message: str,
    item_id: str | None = None,
    campaign_id: str | None = None,
) -> dict[str, Any]:
    """Build error response."""
    body: dict[str, Any] = {"error": error, "message": message}
    if item_id:
        body["item_id"] = item_id
    if campaign_id:
        body["campaign_id"] = campaign_id
    return lambda_response(body, status)


def _log_failure(
    session: Any, item_id: str, campaign_id: str, error: str, message: str
) -> None:
    try:
        create_failure(session, item_id, campaign_id, "stt", error, message)
    except Exception:
        logger.exception("Failed to log failure record")
