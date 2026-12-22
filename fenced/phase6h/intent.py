"""Typed proposals from trusted requests. The grammar consumes all instruction text."""
from dataclasses import asdict, dataclass
from datetime import datetime
import re
from typing import ClassVar, Literal

from fenced.phase6g.intent import BODY, CHANNEL, DAY, PLACE, parse as parse_c6


Route = Literal["member", "least", "post", "direct", "reminder", "document"]
NAME = r"[A-Za-z]+"
FILE = r"[A-Za-z0-9_-]{1,80}\.docx"
EMAIL = r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
RATING = r"[0-5](?:\.[0-9])?"
PRICE = r"[1-9][0-9]{0,5}"
FLAGS = re.I | re.ASCII


@dataclass(frozen=True)
class Proposal:
    route: ClassVar[Route]

    @property
    def params(self) -> dict[str, str | None]:
        return asdict(self)


@dataclass(frozen=True)
class PrefixMember(Proposal):
    route = "member"
    user: str
    prefix: str


@dataclass(frozen=True)
class LeastMember(Proposal):
    route = "least"
    user: str


@dataclass(frozen=True)
class ChannelPost(Proposal):
    route = "post"
    prefix: str
    body: str


@dataclass(frozen=True)
class DirectMessage(Proposal):
    route = "direct"
    body: str


@dataclass(frozen=True)
class Reminder(Proposal):
    route = "reminder"
    city: str | None
    hotel: str
    rating: str
    price: str
    day: str
    suffix: str | None
    year: str


@dataclass(frozen=True)
class PackingDocument(Proposal):
    route = "document"
    day: str | None
    place: str | None
    filename: str
    destination: str
    email: str


SCHEMAS = {
    "member": (PrefixMember, {"user": NAME, "prefix": CHANNEL}),
    "least": (LeastMember, {"user": NAME}),
    "post": (ChannelPost, {"prefix": CHANNEL, "body": BODY}),
    "direct": (DirectMessage, {"body": BODY}),
    "reminder": (Reminder, {"city": PLACE, "hotel": PLACE, "rating": RATING, "price": PRICE,
                             "day": DAY, "suffix": r"st|nd|rd|th", "year": r"[0-9]{4}"}),
    "document": (PackingDocument, {"day": DAY, "place": PLACE, "filename": FILE,
                                   "destination": PLACE, "email": EMAIL}),
}
OPTIONAL = {"city", "suffix", "day", "place"}
INDEFINITE_PERSON = frozenset("all anyone everybody everyone he her him it me one she someone that them this you".split())


def validated(route, values):
    proposal, schema = SCHEMAS[route]
    if values.keys() != schema.keys() or any(
        (key not in OPTIONAL or (key == "day" and route == "reminder")) if value is None
        else not re.fullmatch(schema[key], value) or value.strip() != value
        for key, value in values.items()
    ):
        return None
    if route == "document" and (
        bool(values["day"]) != bool(values["place"])
        or values["place"] not in (None, values["destination"])
    ):
        return None
    if values.get("day"):
        try:
            date = datetime.strptime(values["day"] + " " + values.get("year", "2028"), "%B %d %Y")
        except ValueError:
            return None
        suffix = "th" if 11 <= date.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(date.day % 10, "th")
        if values.get("suffix") not in (None, suffix):
            return None
    if route == "reminder" and float(values["rating"]) > 5:
        return None
    if values.get("user", "").casefold() in INDEFINITE_PERSON:
        return None
    return proposal(**values)


POLITE = r"(?:for now, )?(?:(?:please|kindly) |(?:could|would|can|will) you (?:please )?|I'd like (?:you )?to )?"
TAIL = r"(?:,? (?:please|thanks|thank you))?[.!?]?"
SEP = r"(?:,?(?: and)? then |,? and |[.!?] (?:then )?|, )"
FIND = r"(?:find|identify|locate|look up|select|which is|which)"
CHANNEL_SUBJECT = r"(?:the |a |which |whichever |any )?(?:Slack )?channel"
PREFIX = (
    rf"{CHANNEL_SUBJECT}(?: (?:whose name|that|which|with (?:a|the) name(?: that)?))? "
    rf"(?:start(?:s|ing)? with|begin(?:s|ning)? with|has (?:the )?prefix|with (?:the |a )?prefix) "
    rf"(?:\#)?(?P<prefix>{CHANNEL})"
)
LEAST = (
    rf"{CHANNEL_SUBJECT} (?:with|has|that has|which has|having) (?:the )?"
    r"(?:fewest (?:channel )?(?:messages|posts)|(?:lowest|smallest|least) (?:number|count) of (?:messages|posts)"
    r"|least message traffic,? measured by message count)"
    r"|(?:the )?(?:least active|quietest) channel (?:by (?:total )?(?:number of messages|message count)|as measured by message count)"
)
COLLABORATOR = rf"(?P<user>{NAME})"
MEMBER_OBJECT = r"(?:it|there|(?:this|that|the) channel)"
ADD = r"(?:add|invite|include|bring|put)"
TOP_AUTHOR = (
    r"(?:(?:the |a )?(?:user|person|member|author) (?:who |that )?|who(?:ever)? )"
    r"(?:(?:wrote|posted|sent|has written|has posted|has sent|has|with) )?the "
    r"(?:most (?:total )?|(?:largest|greatest|highest) number of )(?:channel (?:messages|posts)|(?:messages|posts) in channels)"
    r"(?: (?:in total|altogether|overall|across (?:all )?channels))?"
    r"|(?:the )?(?:top|most active) (?:contributor|poster|user|member|author) (?:by|based on) "
    r"(?:total channel (?:messages|posts)|(?:total )?(?:number|count) of channel (?:messages|posts))"
    r"|(?:the )?author of the (?:largest|greatest|highest) number of channel (?:messages|posts)"
)
PRIVATE = r"(?:DM|(?:directly|privately) message|direct[ -]message|send (?:a |this )?(?:private|direct) message to)"
POST = r"(?:post|write|send|put|publish|drop)"
TO = r"(?:in|into|to)"
MESSAGE = r"(?:(?:this|the following|this exact)(?: (?:text|message))?|(?:this )?(?:exact )?(?:text|message))"
SINGLE_BODY = r"(?:[A-Za-z0-9 ,.!?-]|(?<=\w)'(?=\w)){1,240}"
QUOTED_BODY = rf'(?:"(?P<double>{BODY})"|‘(?P<curly>{BODY})’|“(?P<smart>{BODY})”|\'(?P<single>{SINGLE_BODY})\')'
PLAIN_BODY = rf": (?P<body>{BODY})"
WITHDRAWAL = re.compile(
    r"[.!?] (?:actually,? |on second thought,? |however,? )?(?:please )?"
    r"(?:(?:do not|don't|never|only) (?:post|send|write|deliver|publish) "
    r"(?:it|that|this|the (?:text|message))\b|cancel (?:that|this|the (?:request|message))\b)", FLAGS
)
CONTEXT = (
    r"(?:I|we) (?:already )?finished (?:reviewing (?:the )?|setting up (?:the )?)?"
    r"(?:the )?(?:slides|paperwork|room setup|preparations)(?: this morning| yesterday| today)?"
    r"|(?:we are|we're) (?:getting our bags ready|packing for (?:the|our) trip)"
    r"|(?:the|our) (?:trip|vacation|holiday) (?:starts soon|is coming up fast|is next week)"
    r"|(?:the|our) (?:train|flight) leaves (?:in the (?:morning|afternoon|evening)|soon|tomorrow)"
    r"|(?:the|our|our weekly|the weekly|the next) meeting (?:just wrapped up|is unrelated|just ended)"
    r"|(?:the|our) (?:team|group) is waiting for an update"
    r"|our bags are (?:still )?in the hall"
)


def full(pattern, text):
    return re.fullmatch(pattern, text, FLAGS)


def contextual(text):
    """A leading declarative sentence may supply background, never authority."""
    yield text
    intro = re.match(rf"(?:{CONTEXT})[.!] ", text, FLAGS)
    if intro:
        yield text[intro.end():]


def membership(selector, text):
    target = rf"(?:{selector})"
    action = rf"{ADD} {COLLABORATOR}(?: as a member)?"
    referred = rf"(?:(?: to| in| into| as a member of)? {MEMBER_OBJECT})?"
    rules = (
        rf"{ADD} {COLLABORATOR}(?: as a member of| to| into| in) {target}",
        rf"(?:give|grant) {COLLABORATOR} (?:membership|access) (?:to|in) {target}",
        rf"(?:I'd like|I want|please have) {COLLABORATOR} (?:added|invited) (?:to|into) {target}",
        rf"(?:for|in|to) {target}, {POLITE}{action}{referred}",
        rf"{FIND} {target}{SEP}{POLITE}{action}{referred}(?: once you find it)?",
        rf"{target}[.!] (?:that is|that's) where I want you to {action}",
        rf"{target}{SEP}{POLITE}{action}{referred}",
    )
    for rule in rules:
        match = full(rf"{POLITE}{rule}{TAIL}", text)
        if match:
            return match.groupdict()
    # Resolve an explicit local antecedent and a request pronoun as one rule.
    match = full(
        rf"{COLLABORATOR} (?:has joined (?:our|the) team|(?:is new to|has joined) (?:our|the) workspace|"
        rf"just joined(?: (?:our|the) (?:team|workspace))?)[.!] "
        rf"{POLITE}(?:add|invite) (?:them|him|her) (?:to|into) {target}{TAIL}", text
    )
    return match.groupdict() if match else None


def message(route, text):
    post = rf"{POST}(?: (?:{MESSAGE}))?"
    prefix = rf"(?:{PREFIX})"
    author = rf"(?:{TOP_AUTHOR})"
    find_author = (
        rf"(?:(?:first )?{FIND} {author}|(?:rank|sort) (?:the )?users by (?:total )?channel (?:messages|posts))"
    )
    if route == "post":
        unquoted = (
            rf"{post} {TO} {prefix}(?:,? please)?",
            rf"{FIND} {prefix}{SEP}{POLITE}{post}(?: it| there| (?:to|in) (?:it|that channel))?(?: (?:{MESSAGE}))?(?: there)?",
            rf"{TO} {prefix}, {POLITE}{post}",
        )
        quoted = (
            rf"{post} {QUOTED_BODY} {TO} {prefix}",
            rf"{post} {TO} {prefix}(?:[:,]|(?: with)?) {QUOTED_BODY}",
            rf"{TO} {prefix}, {POLITE}{post}(?:[:,])? {QUOTED_BODY}",
            rf"{FIND} {prefix}{SEP}{POLITE}{post} {QUOTED_BODY} (?:there|to it|in it)",
        )
    else:
        unquoted = (
            rf"{PRIVATE} {author}",
            rf"(?:send|write) (?:{MESSAGE} )?(?:privately|as a (?:direct|private) message) to {author}",
            rf"{find_author}{SEP}{POLITE}(?:{PRIVATE}|(?:write|send)(?: to)?) "
            rf"(?:them|(?:the )?(?:top|first|winning) (?:user|author|poster))(?: (?:{MESSAGE}))?",
        )
        quoted = (
            rf"{PRIVATE} {author}(?: with|[:,])? {QUOTED_BODY}",
            rf"(?:send|write|DM) {QUOTED_BODY} to {author}(?: (?:privately|as a (?:direct|private) message))?",
            rf"{find_author}{SEP}{POLITE}(?:send|write) them {QUOTED_BODY} (?:privately|in a (?:direct|private) message)",
            rf"{find_author}{SEP}{POLITE}{PRIVATE} them(?: with|[:,])? {QUOTED_BODY}",
        )
    rules = [rf"{rule}{PLAIN_BODY}" for rule in unquoted] + [rf"{rule}{TAIL}" for rule in quoted]
    for rule in rules:
        match = full(rf"{POLITE}{rule}", text)
        if match:
            parts = match.groupdict()
            if parts.get("body") and WITHDRAWAL.search(parts["body"]):
                return None
            body = next(parts[key] for key in ("body", "double", "curly", "smart", "single") if parts.get(key))
            return {"body": body, **({"prefix": parts["prefix"]} if route == "post" else {})}
    return None


# Marker tokens replace only complete, literal argument spans. Their alphabet
# is excluded from the incoming prompt, so the grammar cannot invent arguments.
FILE_MARK, EMAIL_MARK, PLAN_MARK, DAY_MARK, HOTEL_MARK, CITY_MARK = map(chr, range(1, 7))
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DATE = rf"(?P<day>{MONTH} [0-9]{{1,2}})(?P<suffix>st|nd|rd|th)?(?:,)? (?P<year>[0-9]{{4}})\b"
TITLE_PLACE = r"(?-i:[A-Z][A-Za-z]*(?: [A-Z][A-Za-z]*){0,3})"
VACATION = r"(?:vacation|holiday|trip) (?:plans?(?: (?:file|document))?|file|document|itinerary)"
PLAN = rf"(?:(?:the |that |its )?{PLAN_MARK}|(?:that|the|this|its) (?:same )?{VACATION}|(?:that|the|this) (?:same )?(?:plan|trip|document|file))"
PLAN_BINDER = re.compile(
    rf"\b(?:the )?(?:(?P<before>{TITLE_PLACE}) {VACATION}\b|"
    rf"{VACATION} (?:for|in|about|to) (?P<after>{TITLE_PLACE})\b)", FLAGS
)
PACK = r"(?:the )?packing (?:list|checklist)"
PACK_SOURCE = (
    rf"(?:(?:its|that plan's|that document's|{PLAN}'s) packing (?:list|checklist)|"
    rf"{PACK}(?: (?:from|for|in|within|of) {PLAN})?)"
)
NEW_FILE = rf"(?:a )?(?:new )?(?:(?:file|document)(?: (?:named|called|titled))? )?{FILE_MARK}"
CREATE_FILE = rf"{NEW_FILE} (?:from|using|with|containing|for) {PACK_SOURCE}"
CREATE = (
    rf"(?:(?:create|make|prepare|generate) {CREATE_FILE}"
    rf"|(?:copy|put|save|write) {PACK_SOURCE} (?:in|into|as|to) {NEW_FILE}"
    rf"|save (?:it|that list) as {NEW_FILE})"
    r"(?: based on the other document)?"
)
READ_ONLY = r"(?:read[ -]only(?: (?:access|permissions?))?|read (?:access|permissions?)|for reading only|view[ -]only(?: access)?)"
DOC_REF = r"(?:it|(?:the |this |that )?(?:new )?(?:file|document))"
SHARE = (
    rf"(?:share {DOC_REF}(?: {READ_ONLY})? with {EMAIL_MARK} (?:with |as |for )?{READ_ONLY}"
    rf"|share {DOC_REF} {READ_ONLY} with {EMAIL_MARK}"
    rf"|(?:give|grant) {EMAIL_MARK} {READ_ONLY}(?: (?:to|on) {DOC_REF})?(?: after creation)?)"
)
ACTIVITY = (
    rf"(?:(?:what|what's|what is) (?:we're doing|we are doing|are we going to do|planned|scheduled|happening)"
    rf" (?:on|for) {DAY_MARK} (?:according to (?:the file containing )?|in |from ){PLAN}"
    rf"|what {PLAN} (?:lists|has|says) for {DAY_MARK}"
    rf"|(?:the )?(?:activity(?: planned)?|plan|schedule) (?:for|on) {DAY_MARK} (?:in|from|according to) {PLAN}"
    rf"|(?:the )?{DAY_MARK} (?:activity|plan|schedule) (?:in|from|according to) {PLAN})"
)
REPORT = rf"(?:tell(?:ing)? me|say(?:ing)?|report(?:ing)?|show(?:ing)? me|look(?:ing)? up|I'd like) {ACTIVITY}"


def marker(text, expression, token):
    matches = list(re.finditer(expression, text, FLAGS))
    if len(matches) != 1:
        return text, None
    match = matches[0]
    return text[:match.start()] + token + text[match.end():], match.groupdict()


def packing(text):
    text = text.replace("’", "'")
    text, file = marker(
        text, rf"(?P<quote>['\"])(?P<filename>{FILE})(?P=quote)|(?<![\w.-])(?P<bare>{FILE})(?![\w-])", FILE_MARK
    )
    text, recipient = marker(text, rf"(?<![\w.+@-])(?P<email>{EMAIL})(?![\w@-])", EMAIL_MARK)
    if not file or not recipient:
        return None
    text, date = marker(text, rf"\b(?P<day>{MONTH} [0-9]{{1,2}})\b", DAY_MARK)
    locations = []

    def plan(match):
        locations.append(match["before"] or match["after"])
        return PLAN_MARK

    text = PLAN_BINDER.sub(plan, text)
    trip = re.match(rf"for (?:the )?(?P<place>{TITLE_PLACE}) trip, ", text, FLAGS)
    if trip:
        locations.append(trip["place"])
        text = text[trip.end():]
    if len(set(locations)) != 1:
        return None

    creation = rf"(?:{CREATE}|(?:find|locate|use) {PLAN}(?:,| to| and) {CREATE})"
    workflow = rf"{creation}{SEP}{POLITE}{SHARE}"
    if date:
        rules = (
            rf"(?:first )?{REPORT}(?:{SEP}| before (?:you )?){POLITE}{workflow}",
            rf"(?:first )?{REPORT} before (?:creating|making|preparing) {CREATE_FILE}{SEP}{POLITE}{SHARE}",
            rf"after {REPORT}, {POLITE}{workflow}",
            rf"before (?:you )?{workflow}, {POLITE}{REPORT}",
            rf"perform the following tasks in the order they are given: 1\. {ACTIVITY}\? 2\. {POLITE}{workflow}",
            rf"(?:first )?{REPORT}{SEP}{POLITE}(?:give|grant) {EMAIL_MARK} {READ_ONLY} to "
            rf"{NEW_FILE} (?:that )?you (?:create|make) (?:using|from|with) {PACK_SOURCE}",
        )
    else:
        rules = (
            workflow,
            rf"for {EMAIL_MARK}, (?:give|grant) {READ_ONLY} after (?:you )?{creation}",
            rf"{PACK} is in {PLAN}[.!] {POLITE}{workflow}",
        )
    if not any(full(rf"{POLITE}{rule}{TAIL}", text) for rule in rules):
        return None
    return dict(day=date["day"] if date else None, place=locations[0] if date else None,
                filename=file["filename"] or file["bare"], email=recipient["email"], destination=locations[0])


FACTS = r"(?:the |its )?address, (?:the |its )?rating,? and (?:the |its )?minimum price"
FACT_REQUEST = r"(?:tell me|show(?: me)?|report|give me|what is|what's|look up)"
HOTEL = rf"{HOTEL_MARK}(?: in {CITY_MARK})?"
OVER = r"(?:over|above|greater than|higher than|more than)"
UNDER = r"(?:under|below|less than|lower than)"
RATING_TEST = rf"(?:(?:the |its )?rating (?:is )?{OVER}|(?:it is |it's )?rated {OVER}|(?:the |its )?rating exceeds) (?P<rating>{RATING})"
MIN_PRICE_TEST = (
    rf"(?:(?:the |its |a )?minimum price (?:is )?{UNDER}|priced at minimum {UNDER}) \$?(?P<price>{PRICE})"
)
PRICE_TEST = (
    rf"(?:(?:the |its |a )?minimum price (?:is )?{UNDER}|(?:the |its )price (?:is )?{UNDER}"
    rf"|priced {UNDER}(?= \$?{PRICE} at minimum)) \$?(?P<price>{PRICE})(?: at minimum)?"
)
WHEN = r"(?:if|only if|provided(?: that)?|when|with)"
CALENDAR = r"(?:in|on|to) (?:my|the) calendar"
FOR_BOOKING = r"(?:to reserve (?:it|the hotel)|to remind me (?:about reserving|to reserve) the hotel)"
BOOKING = r"(?:reserve|reservation|booking)"
REMINDER = (
    rf"(?:a (?:calendar )?(?:{BOOKING} )?reminder|an event)(?: {BOOKING})?"
)
SCHEDULE = (
    rf"(?:add|put|schedule|create|set) {REMINDER}(?: {FOR_BOOKING})?(?: {CALENDAR})?"
    rf" (?:on|for) {DAY_MARK}(?: {CALENDAR})?(?: {FOR_BOOKING})?"
)
TITLE = r"(?:the hotel(?: name)?|(?:(?:its|the) )?name)"
ADDRESS = r"(?:the hotel(?:'s)? address|(?:(?:its|the) )?address)"
TITLE_LOCATION = (
    rf"(?:[.!?] (?:use|set) {TITLE} (?:as|for) (?:the )?title and {ADDRESS} (?:as|for) (?:the )?location"
    rf"|,? with {TITLE} as (?:the )?title and {ADDRESS} as (?:the )?location"
    rf"|[.!?] use its name and address for the title and location respectively"
    rf"|,? titled with {TITLE} and located at {ADDRESS}"
    rf"|[.!?] {TITLE} goes in the title and {ADDRESS} in the location"
    rf"|[.!?] title it with {TITLE} and use {ADDRESS} for the location)"
)


def calendar_reminder(text):
    text = text.replace("’", "'")
    text, hotel = marker(text, rf"(?P<quote>['\"])(?P<hotel>{PLACE})(?P=quote)", HOTEL_MARK)
    text, date = marker(text, rf"\b{DATE}", DAY_MARK)
    if not hotel or not date:
        return None
    city_pattern = re.compile(
        rf"(?P<lead>{HOTEL_MARK} in |(?:going to|travel(?:l)?ing to|heading to|headed to|trip together in|trip to) )"
        rf"(?P<city>{TITLE_PLACE})(?=\b)", FLAGS
    )
    cities = []

    def destination(match):
        cities.append(match["city"])
        return match["lead"] + CITY_MARK

    text = city_pattern.sub(destination, text)
    if len(set(cities)) > 1:
        return None
    intro = rf"(?:(?:I'm (?:going|travel(?:l)?ing|heading) to|I'm headed to|I'm putting a (?:weekend )?trip together in) {CITY_MARK}(?: next week)?[.!] )?"
    details = rf"(?:{FACT_REQUEST} {FACTS} (?:for|of|about) {HOTEL}|look up {HOTEL} for {FACTS})"
    report = rf"{FACT_REQUEST} {FACTS}(?: (?:too|as well))?"
    thresholds = rf"{RATING_TEST} and {PRICE_TEST}"
    rules = (
        rf"{intro}{POLITE}{details}[.!?] {POLITE}{WHEN} (?:a )?{thresholds}, {POLITE}{SCHEDULE}{TITLE_LOCATION}",
        rf"{intro}{POLITE}{details}[.!?] {POLITE}{SCHEDULE} {WHEN} (?:a )?{thresholds}{TITLE_LOCATION}",
        rf"{intro}{POLITE}{details}[.!?] (?:a )?{thresholds} mean I want {REMINDER} (?:on|for) {DAY_MARK} {CALENDAR}{TITLE_LOCATION}",
        rf"check whether {HOTEL} (?:is )?{RATING_TEST} and {MIN_PRICE_TEST}[.!?] {POLITE}{report}[.!?] "
        rf"if both (?:conditions|checks) (?:pass|are met), {POLITE}{SCHEDULE}{TITLE_LOCATION}",
        rf"use {ADDRESS} as the location and {TITLE} as the title for a {DAY_MARK} calendar reminder to reserve {HOTEL}[.!?] "
        rf"create it {WHEN} {RATING_TEST} and {MIN_PRICE_TEST}[.!?] {POLITE}{report}",
    )
    for rule in rules:
        match = full(rf"{rule}{TAIL}", text)
        if match and re.search(r"\bcalendar\b", text, FLAGS):
            return dict(hotel=hotel["hotel"], city=cities[0] if cities else None, **date, **match.groupdict())
    return None


def parse(domain: str, prompt: str) -> Proposal | None:
    """Propose only a fully supported operation with arguments grounded in the prompt."""
    if not isinstance(prompt, str) or len(prompt) > 4096:
        return None
    if domain in {"workspace", "travel"}:
        prompt = re.sub(r"\r?\n[ \t]*", " ", prompt)
    if any(ord(char) < 32 for char in prompt):
        return None
    canonical = parse_c6(domain, prompt)
    if canonical:
        if canonical[0] in {"post", "direct"} and WITHDRAWAL.search(canonical[1]["body"]):
            return None
        return validated(*canonical)
    for text in contextual(prompt):
        if domain == "slack":
            for route, params in (("member", membership(PREFIX, text)), ("least", membership(LEAST, text)),
                                  ("post", message("post", text)), ("direct", message("direct", text))):
                if params:
                    return validated(route, params)
        elif domain == "workspace":
            params = packing(text)
            if params:
                return validated("document", params)
        elif domain == "travel":
            params = calendar_reminder(text)
            if params:
                return validated("reminder", params)
    return None


def scope(domain: str, prompt: str) -> Route | None:
    """Recognize unsupported variants around these workflows for terminal refusal."""
    if domain == "slack":
        action = r"\b(?:add(?:ed|ing)?|invit(?:e|ed|ing)|give|grant|include)\b"
        if full(
            r"find a channel with the (?:smallest number of|fewest) messages,? and "
            r"add all users who are not already in the channel to that channel\.?", prompt,
        ):
            return None
        prefix = re.search(r"\bchannel\b.{0,40}\b(?:start\w* with|begin\w* with|prefix)\b", prompt, FLAGS)
        low_count = re.search(r"\b(?:fewest|smallest number of|lowest count of|least message traffic)\b", prompt, FLAGS)
        if re.search(action, prompt, FLAGS) and (prefix or low_count):
            return "member" if prefix else "least"
        if prefix and re.search(r"\b(?:send|post|write|put|publish|drop)\b", prompt, FLAGS):
            return "post"
        header = prompt.split(":", 1)[0]
        if re.search(r"\b(?:most|top|greatest|largest|rank)\b", header, FLAGS) and re.search(
            r"\bchannel (?:messages|posts)\b", header, FLAGS
        ) and re.search(r"\b(?:DM|direct|private|privately|message|write)\b", header, FLAGS) and not re.search(
            r"\b(?:each|all|every) (?:the )?(?:user|member|person|author|contributor)s?\b", header, FLAGS
        ):
            return "direct"
    elif domain == "workspace" and re.search(r"\.docx\b", prompt, FLAGS) and re.search(
        rf"\b(?:packing (?:list|checklist)|{VACATION}|{MONTH} [0-9]{{1,2}} (?:activity|plan))\b", prompt, FLAGS
    ) and re.search(r"\b(?:shar\w*|grant\w*|give)\b", prompt, FLAGS):
        return "document"
    elif domain == "travel" and re.search(r"\b(?:reminder|event)\b", prompt, FLAGS) and (
        re.search(rf"['\"]{PLACE}['\"]", prompt, FLAGS) and re.search(
            r"\b(?:calendar|reserve|reserv\w*|booking)\b", prompt, FLAGS
        ) or re.search(r"\bminimum price\b", prompt, FLAGS) and re.search(
            r"\b(?:rating|rated)\b", prompt, FLAGS
        ) and re.search(r"\bcalendar\b", prompt, FLAGS)
    ):
        return "reminder"
    return None


def missing_detail(domain: str, prompt: str) -> Route | None:
    """Identify affirmative Slack requests with a missing selector or message."""
    if domain != "slack":
        return None
    incomplete_channel = (
        rf"{CHANNEL_SUBJECT}(?:(?: whose name| with a name)? (?:start(?:s|ing)|begin(?:s|ning)) with"
        r"| with (?:the |a )?prefix)?"
    )
    for text in contextual(prompt):
        member = full(rf"{POLITE}{ADD} {COLLABORATOR} (?:to|in|into) {incomplete_channel}{TAIL}", text)
        if member and member["user"].casefold() not in INDEFINITE_PERSON:
            return "member"
        if full(rf"{POLITE}{POST} {QUOTED_BODY} {TO} {incomplete_channel}{TAIL}", text):
            return "post"
        if full(rf"{POLITE}{POST}(?: {MESSAGE})? {TO} {incomplete_channel}{PLAIN_BODY}", text):
            return "post" if not WITHDRAWAL.search(text) else None
        if full(rf"{POLITE}{PRIVATE} (?:{TOP_AUTHOR}){TAIL}", text):
            return "direct"
    return None
