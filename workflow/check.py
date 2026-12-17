import json, os, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

URL = os.environ["https://api.computicket.dk/v2/arrangements?language=en"]          # the JSON endpoint from step 1
TOPIC = os.environ["kai-tickets-x7f93kd82q"]        # your secret ntfy topic
PAGE = "https://computicket.dk/kbhswc/booking?types=44&types=45&organizers=103829"
MIN_TICKETS = 2
STATE_FILE = "state.json"

def extract_events(data):
    """ADAPT TO THE REAL JSON. Return {event_key: tickets_available}
    for Wellness KAI / Wellness KAI Weekend (types 44 and 45)."""
    events = {}
    for e in data:  # example shape only
        key = f"{e['type']}-{e['date']}"
        events[key] = int(e["available"])
    return events

def notify(text):
    req = urllib.request.Request(
        f"https://ntfy.sh/{TOPIC}", data=text.encode("utf-8"),
        headers={"Title": "Wellness KAI tickets available",
                 "Priority": "high", "Click": PAGE, "Tags": "ticket"})
    urllib.request.urlopen(req, timeout=15)

def main():
    now = datetime.now(ZoneInfo("Europe/Copenhagen"))
    if not (7 <= now.hour < 23):
        return  # outside window: do nothing, state untouched

    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    data = json.load(urllib.request.urlopen(req, timeout=20))
    events = extract_events(data)

    try:
        notified = set(json.load(open(STATE_FILE)))
    except FileNotFoundError:
        notified = set()

    ok = {k for k, n in events.items() if n >= MIN_TICKETS}
    new = ok - notified
    if new:
        notify("Tickets available: " + ", ".join(
            f"{k} ({events[k]})" for k in sorted(new)))
    json.dump(sorted(ok), open(STATE_FILE, "w"))

main()