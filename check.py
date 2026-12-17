import json, os, urllib.request, urllib.error
from datetime import datetime
from zoneinfo import ZoneInfo

URL = os.environ["https://api.computicket.dk/v2/arrangements?language=en"]          # the JSON endpoint from step 1
TOPIC = os.environ["kai-tickets-x7f93kd82q"]        # your secret ntfy topic
PAGE = "https://computicket.dk/kbhswc/booking?types=44&types=45&organizers=103829"
ARRANGEMENT_IDS = {44, 45}   # Wellness KAI, Wellness KAI weekend
MIN_TICKETS = 2
STATE_FILE = "state.json"

def notify(text, title="Wellness KAI tickets available"):
    if not TOPIC.strip():
        raise SystemExit("NTFY_TOPIC secret is empty or missing")
    if "/" in TOPIC or "ntfy.sh" in TOPIC:
        raise SystemExit("NTFY_TOPIC must be the topic name only, e.g. kai-tickets-x7f93kd82q")
    req = urllib.request.Request(
        f"https://ntfy.sh/{TOPIC.strip()}", data=text.encode("utf-8"),
        headers={"Title": title, "Priority": "high", "Click": PAGE,
                 "Tags": "ticket", "User-Agent": "Mozilla/5.0"})
    try:
        urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ntfy returned HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")

def fetch():
    req = urllib.request.Request(URL, headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Origin": "https://computicket.dk",
        "Referer": "https://computicket.dk/"})
    return json.load(urllib.request.urlopen(req, timeout=20))

def free_slots(data):
    """Return {interval_id: (title, from, to, freeSpots)} for the wanted types."""
    out = {}
    for arr in data["data"]:
        if arr["id"] not in ARRANGEMENT_IDS:
            continue
        for iv in arr["intervals"]:
            out[str(iv["id"])] = (arr["title"], iv["fromDateTime"],
                                  iv["toDateTime"], iv["freeSpots"])
    return out

def fmt(slot):
    title, f, t, n = slot
    f, t = datetime.fromisoformat(f), datetime.fromisoformat(t)
    return f"{title}: {f:%a %d %b %H:%M}-{t:%H:%M} ({n} free)"

def main():
    if os.environ.get("TEST_PUSH") == "true":
        notify("Test notification from GitHub Actions", "Test")
        return

    now = datetime.now(ZoneInfo("Europe/Copenhagen"))
    if not (7 <= now.hour < 23):
        return  # outside window: do nothing, state untouched

    slots = free_slots(fetch())
    try:
        notified = set(json.load(open(STATE_FILE)))
    except FileNotFoundError:
        notified = set()

    ok = {k for k, s in slots.items() if s[3] >= MIN_TICKETS}
    new = sorted(ok - notified, key=lambda k: slots[k][1])
    if new:
        lines = [fmt(slots[k]) for k in new[:10]]
        if len(new) > 10:
            lines.append(f"...and {len(new) - 10} more")
        notify("\n".join(lines))
    json.dump(sorted(ok), open(STATE_FILE, "w"))

main()
