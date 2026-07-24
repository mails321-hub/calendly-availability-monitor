import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

EVENT_TYPE_UUID = os.environ["CALENDLY_EVENT_TYPE_UUID"]
SCHEDULING_LINK_UUID = os.environ["CALENDLY_SCHEDULING_LINK_UUID"]
TIMEZONE = os.environ["CALENDLY_TIMEZONE"]
BOOKING_URL = os.environ["CALENDLY_BOOKING_URL"]
LOOKAHEAD_DAYS = int(os.environ.get("LOOKAHEAD_DAYS", "21"))

GMAIL_ADDRESS = os.environ["GMAIL_ADDRESS"]
GMAIL_APP_PASSWORD = os.environ["GMAIL_APP_PASSWORD"]
NOTIFY_EMAIL = os.environ["NOTIFY_EMAIL"]

RANGE_API_URL = (
    f"https://calendly.com/api/booking/event_types/{EVENT_TYPE_UUID}/calendar/range"
)

STATE_FILE = BASE_DIR / "notified_slots.json"
LOG_FILE = BASE_DIR / "monitor.log"
