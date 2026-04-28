import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from config import get_settings
from logger_config import get_logger

settings = get_settings()
logger = get_logger(__name__)


def _botpress_table_configured() -> bool:
    return all(
        [
            settings.BOTPRESS_API_TOKEN,
            settings.BOTPRESS_BOT_ID,
            settings.BOTPRESS_TABLE_NAME,
            settings.BOTPRESS_TABLE_KEY_COLUMN,
        ]
    )


def capture_track_order_email(email: str) -> bool:
    """Upsert a track-order email into the configured Botpress table."""

    if not _botpress_table_configured():
        logger.info("Skipping Botpress email capture because Botpress table settings are incomplete.")
        return False

    table_name = quote(settings.BOTPRESS_TABLE_NAME, safe="")
    api_url = f"{settings.BOTPRESS_TABLE_API_BASE.rstrip('/')}/{table_name}/rows/upsert"
    payload = {
        "rows": [
            {
                settings.BOTPRESS_TABLE_KEY_COLUMN: email,
            }
        ],
        "keyColumn": settings.BOTPRESS_TABLE_KEY_COLUMN,
        "waitComputed": True,
    }

    request = Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {settings.BOTPRESS_API_TOKEN}",
            "Content-Type": "application/json",
            "x-bot-id": settings.BOTPRESS_BOT_ID,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=settings.BOTPRESS_API_TIMEOUT_SECONDS) as response:
            response_body = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        logger.warning("Botpress email capture failed with HTTP %s: %s", exc.code, error_body)
        return False
    except URLError as exc:
        logger.warning("Botpress email capture failed to reach the API: %s", exc)
        return False
    except json.JSONDecodeError as exc:
        logger.warning("Botpress email capture returned invalid JSON: %s", exc)
        return False

    errors = response_body.get("errors", [])
    if errors:
        logger.warning("Botpress email capture returned row errors: %s", errors)
        return False

    inserted = response_body.get("inserted", [])
    updated = response_body.get("updated", [])
    return bool(inserted or updated)
