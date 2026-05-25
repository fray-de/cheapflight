from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.config import resolve_iata, CHINA_AIRPORTS

router = APIRouter(prefix="/api/flights", tags=["flights"])


class SearchRequest(BaseModel):
    origin: str
    destination: str
    departure_date: str
    return_date: Optional[str] = None
    trip_type: str = "oneway"
    cabin_class: str = "ECONOMY"
    adults: int = 1


@router.post("/search")
def search_flights(req: SearchRequest):
    from app.amadeus_client import search_flights as do_search
    from app.config import AMADEUS_CLIENT_ID

    if not AMADEUS_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Amadeus API not configured. Please set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET in .env")

    origin = resolve_iata(req.origin)
    destination = resolve_iata(req.destination)

    try:
        result = do_search(
            origin=origin,
            destination=destination,
            departure_date=req.departure_date,
            adults=req.adults,
            trip_type=req.trip_type,
            return_date=req.return_date,
            cabin_class=req.cabin_class,
        )
        return {
            "origin": origin,
            "destination": destination,
            **result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/airports")
def list_airports():
    return [
        {"city": city, "codes": codes}
        for city, codes in CHINA_AIRPORTS.items()
    ]
