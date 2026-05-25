import logging
import time
from typing import Optional
from app.config import AMADEUS_CLIENT_ID, AMADEUS_CLIENT_SECRET, AMADEUS_HOSTNAME
from app.currency import convert_to_cny

logger = logging.getLogger(__name__)

_client = None


def get_client():
    global _client
    if _client is None:
        try:
            from amadeus import Client
            _client = Client(
                client_id=AMADEUS_CLIENT_ID,
                client_secret=AMADEUS_CLIENT_SECRET,
                hostname=AMADEUS_HOSTNAME,
            )
        except Exception as e:
            logger.error(f"Failed to initialize Amadeus client: {e}")
            raise
    return _client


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
    client = get_client()

    params = {
        "originLocationCode": origin,
        "destinationLocationCode": destination,
        "departureDate": departure_date,
        "adults": adults,
        "travelClass": cabin_class,
        "currencyCode": "CNY",
        "max": max_results,
    }
    if trip_type == "roundtrip" and return_date:
        params["returnDate"] = return_date

    for attempt in range(3):
        try:
            response = client.shopping.flight_offers_search.get(**params)
            offers = response.data
            if not offers:
                return {"offers": [], "lowest_price_cny": None}

            results = []
            for offer in offers:
                price_info = offer.get("price", {})
                raw_price = float(price_info.get("grandTotal", price_info.get("total", 0)))
                currency = price_info.get("currency", "CNY")
                price_cny = convert_to_cny(raw_price, currency)

                itineraries = offer.get("itineraries", [])
                segments = itineraries[0].get("segments", []) if itineraries else []
                first_seg = segments[0] if segments else {}
                airline = first_seg.get("carrierCode", "")
                flight_number = airline + first_seg.get("number", "")

                results.append({
                    "price_cny": price_cny,
                    "raw_price": raw_price,
                    "currency": currency,
                    "airline": airline,
                    "flight_number": flight_number,
                    "stops": len(segments) - 1,
                    "duration": itineraries[0].get("duration", "") if itineraries else "",
                    "departure_time": first_seg.get("departure", {}).get("at", ""),
                    "arrival_time": segments[-1].get("arrival", {}).get("at", "") if segments else "",
                    "offer_id": offer.get("id", ""),
                })

            results.sort(key=lambda x: x["price_cny"])
            return {
                "offers": results,
                "lowest_price_cny": results[0]["price_cny"] if results else None,
            }

        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "rate" in err_str.lower():
                wait = 2 ** attempt
                logger.warning(f"Rate limited, retrying in {wait}s")
                time.sleep(wait)
            else:
                logger.error(f"Amadeus search error: {e}")
                raise

    raise RuntimeError("Amadeus API rate limit exceeded after retries")
