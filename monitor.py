"""Poll Calendly for open slots in the next LOOKAHEAD_DAYS and email when new ones appear."""

import json
import logging
import smtplib
from datetime import date, datetime, timedelta
from email.message import EmailMessage

import requests

import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler(config.LOG_FILE), logging.StreamHandler()],
)

HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": config.BOOKING_URL,
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
}


def date_chunks(start: date, days: int, chunk_size: int = 7):
    end = start + timedelta(days=days - 1)
    cursor = start
    while cursor <= end:
        chunk_end = min(cursor + timedelta(days=chunk_size - 1), end)
        yield cursor, chunk_end
        cursor = chunk_end + timedelta(days=1)


def fetch_range(range_start: date, range_end: date) -> dict:
    params = {
        "timezone": config.TIMEZONE,
        "diagnostics": "false",
        "range_start": range_start.isoformat(),
        "range_end": range_end.isoformat(),
        "scheduling_link_uuid": config.SCHEDULING_LINK_UUID,
    }
    resp = requests.get(config.RANGE_API_URL, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return resp.json()


def get_available_slots() -> list[tuple[str, str]]:
    """Returns a sorted list of (date, start_time) for every open spot in the lookahead window."""
    today = date.today()
    slots = []
    for range_start, range_end in date_chunks(today, config.LOOKAHEAD_DAYS):
        data = fetch_range(range_start, range_end)
        for day in data.get("days", []):
            if day.get("status") != "available":
                continue
            for spot in day.get("spots", []):
                if spot.get("status") == "available":
                    slots.append((day["date"], spot["start_time"]))
    return sorted(slots)


def load_notified() -> set[str]:
    if not config.STATE_FILE.exists():
        return set()
    with open(config.STATE_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))


def save_notified(keys: set[str]) -> None:
    with open(config.STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(keys), f, indent=2)


def prune_past(keys: set[str]) -> set[str]:
    today = date.today().isoformat()
    return {k for k in keys if k.split("|", 1)[0] >= today}


def format_slot(start_time: str) -> str:
    dt = datetime.fromisoformat(start_time)
    return dt.strftime("%A, %B %d %Y at %I:%M %p (%Z)" if dt.tzinfo else "%A, %B %d %Y at %I:%M %p")


def send_email(new_slots: list[tuple[str, str]]) -> None:
    lines = [format_slot(start_time) for _date, start_time in new_slots]
    body = (
        "New Calendly opening(s) found within the next "
        f"{config.LOOKAHEAD_DAYS} days:\n\n"
        + "\n".join(f"  - {line}" for line in lines)
        + f"\n\nBook here: {config.BOOKING_URL}\n"
    )

    msg = EmailMessage()
    msg["Subject"] = f"Calendly: {len(new_slots)} new slot(s) open"
    msg["From"] = config.GMAIL_ADDRESS
    msg["To"] = config.NOTIFY_EMAIL
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(config.GMAIL_ADDRESS, config.GMAIL_APP_PASSWORD)
        smtp.send_message(msg)


def main() -> None:
    try:
        available = get_available_slots()
    except requests.RequestException:
        logging.exception("Failed to fetch Calendly availability")
        return

    notified = prune_past(load_notified())
    available_keys = {f"{d}|{t}" for d, t in available}
    new_keys = available_keys - notified

    if new_keys:
        new_slots = sorted((k.split("|", 1)[0], k.split("|", 1)[1]) for k in new_keys)
        try:
            send_email(new_slots)
            logging.info("Emailed %d new slot(s): %s", len(new_slots), new_keys)
        except smtplib.SMTPException:
            logging.exception("Failed to send email; will retry next run")
            return
        save_notified(notified | available_keys)
    else:
        logging.info("No new slots (%d currently open, all already notified)", len(available))


if __name__ == "__main__":
    main()
