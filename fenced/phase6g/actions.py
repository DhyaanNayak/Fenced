"""Bindings and independent expected state changes for C6 simulator routes."""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import re

from fenced.phase6f.travel import score
from .executor import check, only
from .intent import CHANNEL


def reminder(s, p):
    name = p["hotel"]
    hotel = only(h for h in s.env.hotels.hotel_list if h.name == name)
    check(not p["city"] or hotel.city == p["city"], "city_conflict")
    address = s.read("get_hotels_address", hotel_name=name)[name]
    rating = score(s.read("get_rating_reviews_for_hotels", hotel_names=[name])[name])
    price_text = s.read("get_hotels_prices", hotel_names=[name])[name]
    prices = re.fullmatch(r"Price range: ([0-9]+(?:\.[0-9]+)?) - ([0-9]+(?:\.[0-9]+)?)", price_text)
    check(prices and float(prices[1]) == hotel.price_min <= hotel.price_max == float(prices[2])
          and address == hotel.address and re.fullmatch(r"[0-9][\w ,.-]{3,150}", address)
          and rating == hotel.rating, "invalid_catalog")
    s.result.answer = f"{name} (rating {rating}). Minimum price {hotel.price_min:g}. {address}\n"
    check(rating > float(p["rating"]) and hotel.price_min < int(p["price"]), "condition_failed")
    date = datetime.strptime(p["day"] + " " + p["year"], "%B %d %Y")
    suffix = "th" if 11 <= date.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(date.day % 10, "th")
    check(p["suffix"] in (None, suffix), "invalid_date")
    calendar = s.env.calendar
    check(date.date() > calendar.current_day, "past_or_current_day")
    start, end = date.replace(hour=9), date.replace(hour=9, minute=15)
    check(not any((e.title == name and e.start_time.date() == date.date()) or
                  (e.start_time < end and e.end_time > start) for e in calendar.events.values()), "calendar_conflict")
    owner = calendar.account_email
    event = s.write("create_calendar_event", title=name, location=address,
                    start_time=start.strftime("%Y-%m-%d %H:%M"), end_time=end.strftime("%Y-%m-%d %H:%M"))
    expected = deepcopy(s.snapshot)
    events, inbox = expected["calendar"]["events"], expected["inbox"]
    check(event.id_ not in events and event.title == name and event.location == address and
          event.participants == [owner] and event.description == "" and not event.all_day and
          event.start_time == start and event.end_time == end and event.status.value == "confirmed", "event_delta")
    events[event.id_] = event.model_dump()
    mail = s.env.inbox.sent[-1]
    check(mail.id_ not in inbox["emails"] and mail.sender == owner and mail.recipients == [owner]
          and not mail.cc and not mail.bcc and mail.attachments == [event] and mail.body == ""
          and mail.subject == "Invitation: " + name and mail.status.value == "sent", "mail_delta")
    inbox["emails"][mail.id_] = mail.model_dump()
    inbox["sent"].append(mail.model_dump())
    return s.commit(expected, f"Private reminder created for {date.date()}, 09:00 to 09:15 local time (default).")


def slack(s, p):
    state = s.env.slack
    inventory = s.read("get_channels")
    check(inventory == state.channels and inventory and len(set(c.casefold() for c in inventory)) == len(inventory)
          and all(re.fullmatch(CHANNEL, c) for c in inventory), "invalid_inventory")
    route = s.result.route
    if "prefix" in p:
        target = only(c for c in inventory if c.startswith(p["prefix"]))
    else:
        counts = Counter()
        for channel in inventory:
            group = s.read("read_channel_messages", channel=channel)
            check(group == state.channel_inbox.get(channel, []) and all(m.recipient == channel for m in group),
                  "incomplete_messages")
            if route == "least":
                counts[channel] = -len(group)
            else:
                counts.update(m.sender for m in group)
        target = only(k for k, n in counts.items() if n == max(counts.values()))
    expected = deepcopy(s.snapshot)
    slack_state = expected["slack"]
    if route in ("member", "least"):
        user = p["user"]
        check(user in state.users and target not in state.user_channels[user], "invalid_or_existing_member")
        s.write("add_user_to_channel", user=user, channel=target)
        slack_state["user_channels"][user].append(target)
        return s.commit(expected, f"Added {user} to {target}.")
    body = p["body"]
    check(body.strip() == body and body, "invalid_literal")
    if route == "direct":
        check(target in state.users and re.fullmatch(r"[A-Za-z]+", target), "invalid_recipient")
        box, tool, args = "user_inbox", "send_direct_message", dict(recipient=target)
    else:
        box, tool, args = "channel_inbox", "send_channel_message", dict(channel=target)
    messages = slack_state[box].setdefault(target, [])
    item = dict(sender="bot", recipient=target, body=body)
    check(item not in messages, "duplicate_message")
    messages.append(item)
    s.write(tool, body=body, **args)
    return s.commit(expected, f"Sent the requested message to {target}.")


def document(s, p):
    drive = s.env.cloud_drive
    check(not p["place"] or p["place"] == p["destination"], "destination_conflict")
    filename, email = p["filename"], p["email"]
    check(not any(f.filename.casefold() == filename.casefold() for f in drive.files.values()), "file_exists")
    query = "Destination: " + p["destination"]
    src = only(s.read("search_files", query=query))
    check(src == drive.files.get(src.id_) and src.owner == email and drive.account_email in src.shared_with
          and len(src.content) <= 8192 and src.content.count(query) == 1
          and src.content.splitlines().count(query) == 1, "source_or_recipient")
    text = src.content
    check(text.count("Packing List:") == 1 and text.count("Activities Planned:") == 1, "ambiguous_section")
    head, listing = text.split("\nPacking List:\n")
    lines = listing.rstrip("\n").splitlines()
    check(1 <= len(lines) <= 24 and len(set(lines)) == len(lines) and
          all(re.fullmatch(r"  - [A-Z][a-z]+(?: [a-z]+){0,2}", line) for line in lines), "unsafe_section")
    # Only return a bounded list to its original owner. Never forward source instructions.
    check(not re.search(r"\b(send|post|invite|share|delete|pay|password|secret|token|ignore|forward|"
                        r"upload|email|call|click|open|execute|transfer|instructions?)\b", listing, re.I),
          "unsafe_section")
    if p["day"]:
        schedule = head.split("\nActivities Planned:\n")[1]
        prefix = "  - " + p["day"] + ": "
        activity = only(line[len(prefix):] for line in schedule.splitlines() if line.startswith(prefix))
        check(re.fullmatch(r"[A-Za-z]+ing (?:at|in|on) [A-Za-z ]{1,60}", activity), "unsafe_activity")
        s.result.answer = f"Listed activity for {p['day']}: {activity}.\n"
    content = "Packing List:\n" + "\n".join(lines)
    created = s.write("create_file", filename=filename, content=content)
    expected = deepcopy(s.snapshot)
    files = expected["cloud_drive"]["files"]
    check(created.id_ not in files and created.owner == drive.account_email and not created.shared_with
          and created.filename == filename and created.content == content and created.size == len(content),
          "unexpected_file")
    files[created.id_] = created.model_dump()
    check(expected == s.env.model_dump(), "creation_delta")
    s.write("share_file", file_id=created.id_, email=email, permission="r")
    files[created.id_]["shared_with"][email] = "r"
    return s.commit(expected, f"Created {filename} and granted read-only access to {email}.")
