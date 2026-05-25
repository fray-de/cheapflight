from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.database import get_db, PriceWatch, PriceRecord

router = APIRouter(prefix="/api/prices", tags=["prices"])


@router.get("/{watch_id}/history")
def get_price_history(watch_id: int, days: int = 30, db: Session = Depends(get_db)):
    watch = db.query(PriceWatch).filter(PriceWatch.id == watch_id).first()
    if not watch:
        raise HTTPException(status_code=404, detail="Watch not found")

    since = datetime.utcnow() - timedelta(days=days)
    records = (
        db.query(PriceRecord)
        .filter(PriceRecord.watch_id == watch_id, PriceRecord.recorded_at >= since)
        .order_by(PriceRecord.recorded_at.asc())
        .all()
    )

    return {
        "watch_id": watch_id,
        "records": [
            {
                "price_cny": r.price_cny,
                "airline": r.airline,
                "flight_number": r.flight_number,
                "recorded_at": r.recorded_at.isoformat(),
            }
            for r in records
        ],
    }
