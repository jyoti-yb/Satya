"""
Server-Sent Events for the seller — the push half of "save instant, score lands
a moment later". The worker NOTIFYs 'satya_scores' with the SKU after it writes a
score (via the DB trigger); this endpoint LISTENs on a dedicated async connection
and streams the fresh status to the browser. A plain poll of /listing/{sku}/status
is the always-works fallback.
"""
import asyncio
import psycopg
from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse
from ..auth import require_seller
from ..config import settings
from ..services import analysis

router = APIRouter(tags=["seller"])


@router.get("/listing/{sku_id}/stream")
async def stream_listing(sku_id: str, user=Depends(require_seller)):
    async def event_gen():
        # send the current state immediately so the client renders without waiting
        yield {"event": "status", "data": _json(analysis.status(sku_id))}
        aconn = await psycopg.AsyncConnection.connect(settings.database_url, autocommit=True)
        try:
            await aconn.execute(f"LISTEN {settings.notify_channel}")
            gen = aconn.notifies()
            async for notify in gen:
                if notify.payload == sku_id:
                    yield {"event": "status", "data": _json(analysis.status(sku_id))}
        finally:
            await aconn.close()

    return EventSourceResponse(event_gen())


def _json(obj) -> str:
    import json
    return json.dumps(obj, default=str)
