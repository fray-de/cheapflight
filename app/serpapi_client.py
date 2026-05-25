import logging
import time
from typing import Optional
from app.config import SERPAPI_KEY
from app.currency import convert_to_cny

logger = logging.getLogger(__name__)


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
    from serpapi import GoogleSearch

    # SerpApi travel_class: 1=Economy, 2=PremiumEconomy, 3=Business, 4=First
    cabin_map = {"ECONOMY": 1, "PREMIUM_ECONOMY": 2, "BUSINESS": 3, "FIRST": 4}
    travel_class = cabin_map.get(cabin_class, 1)

    params = {
        "engine": "google_flights",
        "departure_id": origin,
        "arrival_id": destination,
        "outbound_date": departure_date,
        "currency": "CNY",
        "hl": "zh-CN",
        "adults": adults,
        "travel_class": travel_class,
        "type": "2" if trip_type == "roundtrip" else "1",
        "api_key": SERPAPI_KEY,
    }
    if trip_type == "roundtrip" and return_date:
        params["return_date"] = return_date

    for attempt in range(3):
        try:
            search = GoogleSearch(params)
            data = search.get_dict()

            if "error" in data:
                raise RuntimeError(data["error"])

            best_flights = data.get("best_flights", [])
            other_flights = data.get("other_flights", [])
            all_flights = best_flights + other_flights

            if not all_flights:
                return {"offers": [], "lowest_price_cny": None}

            results = []
            for flight in all_flights[:max_results]:
                raw_price = flight.get("price", 0)
                # SerpApi returns price in requested currency (CNY)
                price_cny = convert_to_cny(float(raw_price), "CNY")

                legs = flight.get("flights", [])
                first_leg = legs[0] if legs else {}
                airline = first_leg.get("airline", "")
                flight_number = first_leg.get("flight_number", "")
                departure_time = first_leg.get("departure_airport", {}).get("time", "")
                last_leg = legs[-1] if legs else {}
                arrival_time = last_leg.get("arrival_airport", {}).get("time", "")
                total_duration = flight.get("total_duration", 0)
                stops = len(legs) - 1

                results.append({
                    "price_cny": price_cny,
                    "raw_price": raw_price,
                    "currency": "CNY",
                    "airline": airline,
                    "flight_number": flight_number,
                    "stops": stops,
                    "duration": f"{total_duration // 60}h{total_duration % 60}m" if total_duration else "",
                    "departure_time": departure_time,
                    "arrival_time": arrival_time,
                })

            results.sort(key=lambda x: x["price_cny"])
            return {
                "offers": results,
                "lowest_price_cny": results[0]["price_cny"] if results else None,
            }

        except Exception as e:
            if "rate" in str(e).lower() or "429" in str(e):
                wait = 2 ** attempt
                logger.warning(f"Rate limited, retrying in {wait}s")
                time.sleep(wait)
            else:
                logger.error(f"SerpApi search error: {e}")
                raise

    raise RuntimeError("SerpApi rate limit exceeded after retries")
