from typing import Any
import logging

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
import uvicorn


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Mock Lottery Site Receiver")
templates = Jinja2Templates(directory="templates")


LATEST_EVENT: dict[str, Any] = {
    "event": "",
    "payload": {},
}
LATEST_EVENT_VERSION = 0

def build_page_context(event_data: dict[str, Any]) -> dict[str, Any]:
    payload = event_data.get("payload") or {}
    stats = payload.get("stats_snapshot") or {}
    categories = stats.get("categories") or []

    finance_snapshot = payload.get("finance_snapshot") or {}
    jackpot_snapshot = finance_snapshot.get("jackpot") or {}

    sold_tickets = payload.get("participants_count", 0)
    drawn_numbers = payload.get("drawn_numbers") or []
    state = payload.get("state", "")

    jackpot_category = next(
        (item for item in categories if item.get("match_count") == 5),
        None,
    )
    four_category = next(
        (item for item in categories if item.get("match_count") == 4),
        None,
    )
    three_category = next(
        (item for item in categories if item.get("match_count") == 3),
        None,
    )
    two_category = next(
        (item for item in categories if item.get("match_count") == 2),
        None,
    )

    jackpot_winners = jackpot_category.get("exact_now", 0) if jackpot_category else 0

    jackpot_amount = jackpot_snapshot.get("display_amount")
    if not jackpot_amount:
        jackpot_amount = jackpot_category.get("prize_amount", "0") if jackpot_category else "0"

    return {
        "event": event_data.get("event", ""),
        "payload": payload,
        "state": state,
        "draw_code": payload.get("draw_code", "—"),
        "sold_tickets": sold_tickets,
        "participants_count": payload.get("participants_count", 0),
        "grids_total": payload.get("grids_total", 0),
        "drawn_numbers": drawn_numbers,
        "remaining_balls": payload.get("remaining_balls", 0),
        "is_published": payload.get("is_published", False),

        "finance_snapshot": finance_snapshot,
        "jackpot_snapshot": jackpot_snapshot,

        "grid_price": finance_snapshot.get("grid_price", "0"),
        "combinations_amount_total": finance_snapshot.get("combinations_amount_total", "0"),
        "prize_fund_percent": finance_snapshot.get("prize_fund_percent", "0"),
        "prize_fund_amount": finance_snapshot.get("prize_fund_amount", "0"),
        "total_prize_amount": finance_snapshot.get("total_prize_amount", "0"),

        "jackpot_amount": jackpot_amount,
        "jackpot_winners": jackpot_winners,
        "jackpot_base_amount": jackpot_snapshot.get("base_amount", "0"),
        "jackpot_accumulated_before": jackpot_snapshot.get("accumulated_before", "0"),
        "jackpot_accumulated_after": jackpot_snapshot.get("accumulated_after", "0"),
        "jackpot_rollover_amount": jackpot_snapshot.get("rollover_amount", "0"),
        "jackpot_next_display_amount": jackpot_snapshot.get("next_display_amount", "0"),
        "jackpot_applied_to_pool": jackpot_snapshot.get("applied_to_pool", False),
        "jackpot_applied_transaction_id": jackpot_snapshot.get("applied_transaction_id", ""),

        "categories": categories,
        "results_rows": [
            {
                "name": "5 из 5",
                "winners": jackpot_category.get("exact_now", 0) if jackpot_category else 0,
                "prize": jackpot_amount,
            },
            {
                "name": "4 из 5",
                "winners": four_category.get("exact_now", 0) if four_category else 0,
                "prize": four_category.get("prize_amount", "0") if four_category else "0",
            },
            {
                "name": "3 из 5",
                "winners": three_category.get("exact_now", 0) if three_category else 0,
                "prize": three_category.get("prize_amount", "0") if three_category else "0",
            },
            {
                "name": "2 из 5",
                "winners": two_category.get("exact_now", 0) if two_category else 0,
                "prize": two_category.get("prize_amount", "0") if two_category else "0",
            },
        ],
    }


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    context = build_page_context(LATEST_EVENT)
    context["request"] = request
    context["event_version"] = LATEST_EVENT_VERSION
    return templates.TemplateResponse(
        request=request,
        name="live_dashboard.html",
        context=context,
    )


@app.get("/debug/last-event/")
async def debug_last_event():
    return JSONResponse(
        {
            "version": LATEST_EVENT_VERSION,
            "event": LATEST_EVENT,
        }
    )


@app.post("/api/v1/tirage/live/debug/lottery-site-webhook/")
async def lottery_site_webhook(
    request: Request,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    global LATEST_EVENT, LATEST_EVENT_VERSION

    payload: dict[str, Any] = await request.json()

    logger.info("Authorization: %s", authorization)
    logger.info("Received payload: %s", payload)

    LATEST_EVENT = payload
    LATEST_EVENT_VERSION += 1

    return JSONResponse(
        {
            "ok": True,
            "received": payload,
            "authorization": authorization,
            "version": LATEST_EVENT_VERSION,
        }
    )


if __name__ == "__main__":
    uvicorn.run("mock_lottery_site:app", host="127.0.0.1", port=8001, reload=True)
    
# uvicorn mock_lottery_site:app --host 127.0.0.1 --port 8001 --reload