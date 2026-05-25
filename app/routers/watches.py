from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.database import get_db, PriceWatch
from app.config import resolve_iata

router = APIRouter(prefix="/api/watches", tags=["watches"])


class WatchCreate(BaseModel):
    origin: str
    destination: str
    departure_date: str
    return_date: Optional[str] = None
    trip_type: str = "oneway"
    cabin_class: str = "ECONOMY"
    adults: int = 1
    alert_price_cny: Optional[float] = None
    bark_key: Optional[str] = None


class WatchUpdate(BaseModel):
    alert_price_cny: Optional[float] = None
    bark_key: Optional[str] = None
    is_active: Optional[bool] = None


def watch_to_dict(w: PriceWatch) -> dict:
    return {
        "id": w.id,
        "origin": w.origin,
        "destination": w.destination,
        "departure_date": w.departure_date,
        "return_date": w.return_date,
        "trip_type": w.trip_type,
        "cabin_class": w.cabin_class,
        "adults": w.adults,
        "alert_price_cny": w.alert_price_cny,
        "bark_key": w.bark_key,
        "is_active": w.is_active,
        "created_at": w.created_at.isoformat() if w.created_at else None,
        "last_checked_at": w.last_checked_at.isoformat() if w.last_checked_at else None,
    }


@router.get("")
def list_watches(db: Session = Depends(get_db)):
    watches = db.query(PriceWatch).order_by(PriceWatch.created_at.desc()).all()
    result = []
    for w in watches:
        d = watch_to_dict(w)
        latest = sorted(w.records, key=lambda r: r.recorded_at, reverse=True)
        d["latest_price_cny"] = latest[0].price_cny if latest else None
        result.append(d)
    return result


@router.post("")
def create_watch(req: WatchCreate, db: Session = Depends(get_db)):
    origin = resolve_iata(req.origin)
    destination = resolve_iata(req.destination)

    watch = PriceWatch(
        origin=origin,
        destination=destination,
        departure_date=req.departure_date,
        return_date=req.return_date,
        trip_type=req.trip_type,
        cabin_class=req.cabin_class,
        adults=req.adults,
        alert_price_cny=req.alert_price_cny,
        bark_key=req.bark_key,
        is_active=True,
        created_at=datetime.utcnow(),
    )
    db.add(watch)
    db.commit()
    db.refresh(watch)
    return watch_to_dict(watch)


@router.patch("/{watch_id}")
def update_watch(watch_id: int, req: WatchUpdate, db: Session = Depends(get_db)):
    watch = db.query(PriceWatch).filter(PriceWatch.id == watch_id).first()
    if not watch:
        raise HTTPException(status_code=404, detail="Watch not found")
    if req.alert_price_cny is not None:
        watch.alert_price_cny = req.alert_price_cny
    if req.bark_key is not None:
        watch.bark_key = req.bark_key
    if req.is_active is not None:
        watch.is_active = req.is_active
    db.commit()
    return watch_to_dict(watch)


@router.delete("/{watch_id}")
def delete_watch(watch_id: int, db: Session = Depends(get_db)):
    watch = db.query(PriceWatch).filter(PriceWatch.id == watch_id).first()
    if not watch:
        raise HTTPException(status_code=404, detail="Watch not found")
    db.delete(watch)
    db.commit()
    return {"ok": True}


@router.post("/{watch_id}/check")
def manual_check(watch_id: int, db: Session = Depends(get_db)):
    from app.scheduler import check_watch
    from app.config import AMADEUS_CLIENT_ID

    if not AMADEUS_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Amadeus API not configured")

    watch = db.query(PriceWatch).filter(PriceWatch.id == watch_id).first()
    if not watch:
        raise HTTPException(status_code=404, detail="Watch not found")

    try:
        check_watch(watch_id)
        db.refresh(watch)
        d = watch_to_dict(watch)
        latest = sorted(watch.records, key=lambda r: r.recorded_at, reverse=True)
        d["latest_price_cny"] = latest[0].price_cny if latest else None
        return d
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
