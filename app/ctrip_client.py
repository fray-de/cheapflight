import json
import logging
from typing import Optional
from app.currency import convert_to_cny

logger = logging.getLogger(__name__)

CABIN_MAP = {
    "ECONOMY": "Y",
    "PREMIUM_ECONOMY": "S",
    "BUSINESS": "C",
    "FIRST": "F",
}

BROWSER_ARGS = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-blink-features=AutomationControlled",
]

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def _parse_itineraries(captured: list, max_results: int) -> list:
    results = []
    seen: set = set()

    for data in captured:
        d = data.get("data", {})
        itineraries = (
            d.get("flightItineraryList")
            or d.get("routeList")
            or []
        )

        for item in itineraries:
            try:
                segments = item.get("flightSegments", [{}])
                first_seg = segments[0] if segments else {}
                flight_list = first_seg.get("flightList") or [first_seg]
                first_fl = flight_list[0] if flight_list else {}
                last_fl = flight_list[-1] if flight_list else {}

                price_list = item.get("priceList", [])
                if not price_list:
                    continue
                p = price_list[0]
                adult_price = float(p.get("adultPrice") or 0)
                adult_tax = float(p.get("adultTax") or 0)
                total = adult_price + adult_tax
                if total <= 0:
                    continue

                airline = (
                    first_fl.get("marketAirlineCode")
                    or first_fl.get("airlineCode")
                    or ""
                )
                fn = str(first_fl.get("flightNumber") or "")
                dep_time = first_fl.get("departureDateTime", "")
                arr_time = last_fl.get("arrivalDateTime", "")
                stops = len(flight_list) - 1
                raw_duration = first_seg.get("transferDuration") or 0

                key = airline + fn + dep_time
                if key in seen:
                    continue
                seen.add(key)

                results.append({
                    "price_cny": convert_to_cny(total, "CNY"),
                    "raw_price": total,
                    "currency": "CNY",
                    "airline": airline,
                    "flight_number": airline + fn,
                    "stops": stops,
                    "duration": f"{raw_duration // 60}h{raw_duration % 60}m" if raw_duration else "",
                    "departure_time": dep_time,
                    "arrival_time": arr_time,
                })
            except Exception as e:
                logger.debug(f"Skipping flight entry: {e}")

    results.sort(key=lambda x: x["price_cny"])
    return results[:max_results]


def search_flights(
    origin: str,
    destination: str,
    departure_date: str,
    adults: int = 1,
    trip_type: str = "oneway",
    return_date: Optional[str] = None,
    cabin_class: str = "ECONOMY",
    max_results: int = 10,
) -> dict:
    from playwright.sync_api import sync_playwright

    cabin = CABIN_MAP.get(cabin_class, "Y")

    if trip_type == "roundtrip" and return_date:
        url = (
            f"https://flights.ctrip.com/online/list/round-{origin}-{destination}"
            f"?depdate={departure_date}_{return_date}&cabin={cabin}&adult={adults}"
        )
    else:
        url = (
            f"https://flights.ctrip.com/online/list/oneway-{origin}-{destination}"
            f"?depdate={departure_date}&cabin={cabin}&adult={adults}"
        )

    captured: list = []

    def on_response(response):
        try:
            if (
                "itinerary/api" in response.url
                and "products" in response.url
                and response.status == 200
            ):
                body = response.text()
                captured.append(json.loads(body))
        except Exception:
            pass

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=BROWSER_ARGS)
        ctx = browser.new_context(user_agent=UA, locale="zh-CN")
        page = ctx.new_page()
        page.on("response", on_response)

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            # Wait for XHR flight data
            page.wait_for_timeout(6000)
        except Exception as e:
            logger.warning(f"Page navigation issue: {e}")
        finally:
            browser.close()

    if not captured:
        logger.warning(f"No flight data captured: {origin}→{destination} {departure_date}")
        return {"offers": [], "lowest_price_cny": None}

    offers = _parse_itineraries(captured, max_results)
    return {
        "offers": offers,
        "lowest_price_cny": offers[0]["price_cny"] if offers else None,
    }
