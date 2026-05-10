from dataclasses import dataclass

import httpx

from app.core.config import Settings, get_settings


@dataclass(frozen=True)
class TiTilerResponse:
    content: bytes
    status_code: int
    media_type: str | None
    headers: dict[str, str]


class TiTilerClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def cog_info(self, cog_href: str) -> TiTilerResponse:
        response = httpx.get(
            f"{self.settings.titiler_url.rstrip('/')}/cog/info",
            params={"url": cog_href},
            timeout=30.0,
        )
        return TiTilerResponse(
            content=response.content,
            status_code=response.status_code,
            media_type=response.headers.get("content-type"),
            headers=_response_headers(response),
        )


def _response_headers(response: httpx.Response) -> dict[str, str]:
    return {
        key: value
        for key, value in response.headers.items()
        if key.lower() not in {"content-length", "content-encoding", "transfer-encoding", "connection"}
    }


def get_titiler_client() -> TiTilerClient:
    return TiTilerClient()
