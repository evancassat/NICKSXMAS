import csv
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import streamlit as st

NY = ZoneInfo("America/New_York")

st.set_page_config(page_title="DIN-DIN", page_icon="Grams.png")
import base64

photo = Path(__file__).parent / "background.png"
encoded = base64.b64encode(photo.read_bytes()).decode()

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&display=swap');
    .stApp {{
        background-image: url("data:image/png;base64,{encoded}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    [data-testid="stMainBlockContainer"] {{
        background: rgba(255, 255, 255, 0.65);
        color: #222;
    }}
    [data-testid="stMainBlockContainer"] :is(h1, h3, p, label) {{
        color: #222;
    }}
        [data-testid="stMainBlockContainer"] [data-testid="stLinkButton"] p {{
        color: white;
    }}
    [data-testid="stMainBlockContainer"] h1 {{
        font-family: 'Playfair Display', serif !important;
        font-weight: 700 !important;
        text-align: center;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)
st.title("IT'S GRUBBING TIME")
st.write("Merry Christmas! Pick a night and a place.")

with open(Path(__file__).parent / "restaurants.csv", encoding="utf-8-sig") as f:
    places = list(csv.DictReader(f))

today = datetime.now(NY).date()
day = st.date_input("Dinner date", today + timedelta(days=14), min_value=today)
party = st.number_input("People", 1, 12, 2)

areas = sorted({p["neighborhood"] for p in places})
area = st.selectbox("Neighborhood", ["Anywhere"] + areas)


def booking_link(url):
    """Set the date and party size, replacing any already in the link."""
    parts = urlsplit(url.strip())
    query = dict(parse_qsl(parts.query))
    if "resy.com" in parts.netloc:
        query.update(date=day.isoformat(), seats=party)
    elif "opentable.com" in parts.netloc and "/r/" in parts.path:
        query.update(covers=party, dateTime=f"{day.isoformat()}T19:00")
    return urlunsplit(parts._replace(query=urlencode(query)))


def reminder(name, opens, link):
    """A calendar file with an alert 10 minutes before booking opens."""
    fmt = "%Y%m%dT%H%M%SZ"
    start = opens.astimezone(timezone.utc)
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//restaurant-list//EN",
        "BEGIN:VEVENT",
        f"UID:{start.strftime(fmt)}-{name.replace(' ', '')}@restaurant-list",
        f"DTSTAMP:{datetime.now(timezone.utc).strftime(fmt)}",
        f"DTSTART:{start.strftime(fmt)}",
        "DURATION:PT15M",
        f"SUMMARY:Book {name}",
        f"DESCRIPTION:{link}",
        "BEGIN:VALARM", "TRIGGER:-PT10M", "ACTION:DISPLAY",
        "DESCRIPTION:Booking opens soon", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", "",
    ]
    return "\r\n".join(lines)


shown = [p for p in places if area in ("Anywhere", p["neighborhood"])]

for i, p in enumerate(shown):
    with st.container(border=True):
        st.subheader(p["name"])
        st.caption(p["neighborhood"])
        st.write(p["note"])
        link = booking_link(p["link"])
        st.link_button("Reserve", link, type="primary")

        if p["days_ahead"] and p["release_time"]:
            release_day = day - timedelta(days=int(p["days_ahead"]))
            opens = datetime.combine(
                release_day, time.fromisoformat(p["release_time"]), NY
            )
            if opens > datetime.now(NY):
                st.write(f"Booking opens {opens:%A, %B %d at %I:%M %p} New York time.")
                st.download_button(
                    "Add reminder to calendar",
                    reminder(p["name"], opens, link),
                    file_name="reminder.ics",
                    mime="text/calendar",
                    key=f"reminder-{i}",
                )
            else:
                st.write("Booking for this date should already be open.")