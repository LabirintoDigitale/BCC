"""Authenticated HTTP views: card images and a read-only card list (for the watch app)."""

from __future__ import annotations

from aiohttp import web

from homeassistant.components.http import HomeAssistantView

from .const import CARDS_URL, DOMAIN, IMAGE_URL


class BCCImageView(HomeAssistantView):
    """Serve a stored card image (requires auth or a signed path)."""

    url = IMAGE_URL + "/{filename}"
    name = "api:bcc:image"
    requires_auth = True

    async def get(self, request: web.Request, filename: str) -> web.StreamResponse:
        hass = request.app["hass"]
        store = hass.data.get(DOMAIN)
        if store is None:
            return web.Response(status=404)
        path = await hass.async_add_executor_job(store.image_path, filename)
        if path is None:
            return web.Response(status=404)
        # File names change on every upload, so they can be cached forever.
        return web.FileResponse(
            path, headers={"Cache-Control": "private, max-age=31536000, immutable"}
        )


# Fields useful to show a card without images (e.g. on a smartwatch).
CARD_LIST_FIELDS = ("id", "name", "number", "format", "color", "favorite", "notes", "use_count", "updated")


class BCCCardsView(HomeAssistantView):
    """Read-only list of the cards, for clients that only speak plain HTTP.

    GET /api/bcc/cards with a Home Assistant access token returns
    {"version": ..., "cards": [...]}; images are not included.
    """

    url = CARDS_URL
    name = "api:bcc:cards"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass = request.app["hass"]
        store = hass.data.get(DOMAIN)
        if store is None:
            return self.json({"cards": []}, status_code=404)
        cards = [{k: card.get(k) for k in CARD_LIST_FIELDS} for card in store.list()]
        updated = max((c.get("updated") or 0 for c in cards), default=0)
        return self.json({"version": updated, "cards": cards})
