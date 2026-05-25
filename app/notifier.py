import requests
import logging
from app.config import BARK_SERVER

logger = logging.getLogger(__name__)


def send_alert(
    bark_key: str,
    origin: str,
    destination: str,
    departure_date: str,
    price_cny: float,
    alert_price_cny: float,
    airline: str = "",
    flight_number: str = "",
    trip_type: str = "oneway",
    return_date: str = "",
) -> bool:
    if not bark_key:
        return False

    trip_label = "往返" if trip_type == "roundtrip" else "单程"
    date_str = departure_date
    if trip_type == "roundtrip" and return_date:
        date_str = f"{departure_date} ~ {return_date}"

    title = f"机票降价提醒 ¥{price_cny:.0f}"
    body = (
        f"{origin} → {destination} {trip_label}\n"
        f"日期：{date_str}\n"
        f"当前最低价：¥{price_cny:.0f}\n"
        f"您的目标价：¥{alert_price_cny:.0f}"
    )
    if airline or flight_number:
        body += f"\n航班：{airline} {flight_number}".strip()

    try:
        server = BARK_SERVER.rstrip("/")
        url = f"{server}/{bark_key}/{requests.utils.quote(title)}/{requests.utils.quote(body)}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            logger.info(f"Bark alert sent to {bark_key}")
            return True
        logger.warning(f"Bark returned {resp.status_code}: {resp.text}")
    except Exception as e:
        logger.error(f"Bark notification failed: {e}")
    return False
