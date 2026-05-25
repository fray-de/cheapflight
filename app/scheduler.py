import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)
scheduler = BackgroundScheduler()


def check_watch(watch_id: int):
    from app.database import SessionLocal, PriceWatch, PriceRecord
    from app.serpapi_client import search_flights
    from app.notifier import send_alert

    db = SessionLocal()
    try:
        watch = db.query(PriceWatch).filter(PriceWatch.id == watch_id, PriceWatch.is_active == True).first()
        if not watch:
            return

        result = search_flights(
            origin=watch.origin,
            destination=watch.destination,
            departure_date=watch.departure_date,
            adults=watch.adults,
            trip_type=watch.trip_type,
            return_date=watch.return_date,
            cabin_class=watch.cabin_class,
        )

        lowest = result.get("lowest_price_cny")
        if lowest is None:
            logger.info(f"Watch {watch_id}: no flights found")
            return

        top_offer = result["offers"][0] if result["offers"] else {}
        record = PriceRecord(
            watch_id=watch_id,
            price_cny=lowest,
            raw_price=top_offer.get("raw_price"),
            currency=top_offer.get("currency", "CNY"),
            airline=top_offer.get("airline", ""),
            flight_number=top_offer.get("flight_number", ""),
        )
        db.add(record)
        watch.last_checked_at = datetime.utcnow()
        db.commit()

        if watch.alert_price_cny and lowest <= watch.alert_price_cny and watch.bark_key:
            send_alert(
                bark_key=watch.bark_key,
                origin=watch.origin,
                destination=watch.destination,
                departure_date=watch.departure_date,
                price_cny=lowest,
                alert_price_cny=watch.alert_price_cny,
                airline=top_offer.get("airline", ""),
                flight_number=top_offer.get("flight_number", ""),
                trip_type=watch.trip_type,
                return_date=watch.return_date or "",
            )

        logger.info(f"Watch {watch_id} checked: ¥{lowest}")
    except Exception as e:
        logger.error(f"Error checking watch {watch_id}: {e}")
    finally:
        db.close()


def check_all_watches():
    from app.database import SessionLocal, PriceWatch
    db = SessionLocal()
    try:
        watches = db.query(PriceWatch).filter(PriceWatch.is_active == True).all()
        ids = [w.id for w in watches]
    finally:
        db.close()

    for wid in ids:
        try:
            check_watch(wid)
        except Exception as e:
            logger.error(f"Failed watch {wid}: {e}")


def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(check_all_watches, "interval", hours=1, id="check_all", replace_existing=True)
        scheduler.start()
        logger.info("Scheduler started")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
