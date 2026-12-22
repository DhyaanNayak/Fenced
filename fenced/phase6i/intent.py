"""Compose workflow clauses from the trusted request and bind their literal slots."""
from itertools import permutations
import re

from fenced.phase6g.executor import Outcome, Refused, Stage, check
from fenced.phase6g.policy import ROUTES
from fenced.phase6h import intent as c7
from fenced.phase6h import policy as c7_policy


TARGET, TEXT, AUTHOR, RATE, COST = map(chr, range(14, 19))
PERSON = c7.COLLABORATOR
PLEASE = rf"(?:meanwhile, |now, )?{c7.POLITE}"
END = c7.TAIL
NEXT = r"(?:,? (?:and |then |and then )|[.!?] (?:(?:then|after that|afterwards|next),? )?|, )"
FIND = rf"(?:first )?(?:{c7.FIND}|look for|determine)"
CONTEXT = re.compile(
    r"(?:I've got (?:a |another )?(?:separate )?(?:meeting|appointment) coming up"
    r"|I (?:left|forgot) my (?:notes|notebook|bag) (?:in|at) (?:the )?(?:office|home)"
    r"|I'm checking (?:the )?(?:train times|flight times|room reservations|travel arrangements)(?: separately)?"
    r"|we (?:just )?finished (?:picking|choosing) our (?:train |flight )?seats(?: already)?"
    r"|(?:the|our) (?:team|group) wants a quieter (?:space|room|place))[.!] ", c7.FLAGS,
)


def passes(text, *rules):
    return any(c7.full(rf"{PLEASE}(?:{rule}){END}", text) for rule in rules)


def context_options(text):
    yield from c7.contextual(text)
    start = CONTEXT.match(text)
    if start:
        yield text[start.end():]


CHANNEL = r"(?:(?:the|a|which|whichever|any) )?(?:Slack |workspace )?channel"
PREFIX_WORDS = r"(?:starts?|starting|begins?|beginning|opens?|opening)"
PREFIX_VALUE = rf"(?:\#?(?P<plain>{c7.CHANNEL})|\"(?P<double>{c7.CHANNEL})\"|'(?P<single>{c7.CHANNEL})')"
PREFIX = (
    rf"{CHANNEL}(?: name| with (?:a|the) name| whose name| (?:that|which)(?: has a name(?: that)?)?)? "
    rf"{PREFIX_WORDS}(?: with)? {PREFIX_VALUE}(?![\w-])"
)
REVERSE_PREFIX = rf"{CHANNEL} (?:with|having) (?:the )?{PREFIX_VALUE} prefix\b"
FORWARD_PREFIX = rf"{CHANNEL} (?:with|having|has) (?:the )?prefix {PREFIX_VALUE}(?![\w-])"
LOW = r"(?:lowest|smallest|least|fewest|minimum)"
TALLY = r"(?:count|number|tally|total)"
COUNT = rf"(?:(?:total )?(?:message|post) {TALLY}|{TALLY} of (?:channel )?(?:messages|posts))"
LEAST = (
    rf"(?:{CHANNEL}(?: that| which)? (?:has|with|having) (?:the )?(?:{LOW} {COUNT}|(?:fewest|least) (?:messages|posts))"
    rf"|{CHANNEL}(?: that| which)? (?:has|with|having) fewer (?:messages|posts) than (?:every|any) other channel"
    rf"|(?:the )?(?:quietest|least active) (?:Slack |workspace )?channel (?:by|measured by) {COUNT})\b"
)
DESTINATION = rf"(?:it|there|(?:that|this|the) channel|{TARGET})"


def channel_slot(text):
    for rule in (PREFIX, REVERSE_PREFIX, FORWARD_PREFIX, LEAST):
        replaced, parts = c7.marker(text, rf"\b(?:{rule})", TARGET)
        if parts is not None:
            return replaced, next((value for value in parts.values() if value is not None), None)
    return text, None


def membership(text):
    text, prefix = channel_slot(text)
    # A ranking instruction can determine the channel without naming its selector in-line.
    rank = rf"(?:compare|rank|order|sort) (?:the |all )?channels by (?:their )?{COUNT}"
    resolve = rf"once you (?:find|identify|determine) (?:the )?{LOW} (?:{COUNT}|{TALLY}), "
    include = rf"(?:{c7.ADD}) {PERSON}(?: as a member)?"
    if TARGET not in text:
        derived = r"(?:that channel|the (?:lowest-count|least active|quietest) channel)"
        match = c7.full(rf"{PLEASE}{rank}{NEXT}{resolve}{PLEASE}{include} (?:to|in|into) {derived}{END}", text)
        if match:
            return "least", {"user": match["user"]}
        return None
    scenarios = (
        rf"{include} (?:to|in|into) {TARGET}",
        rf"make {PERSON} a member of {TARGET}",
        rf"(?:give|grant) {PERSON} (?:membership|access) (?:in|to) {TARGET}",
        rf"(?:I'd like|I want) {PERSON} (?:added|invited|included) (?:to|in) {TARGET}",
        rf"(?:for|in|to) {TARGET}, {PLEASE}{include}(?: (?:to|in) {DESTINATION})?",
        rf"{FIND} {TARGET}{NEXT}{PLEASE}{include}(?: (?:to|in) {DESTINATION}| there)?",
        rf"use {TARGET} for {PERSON}['’]s (?:new )?membership",
    )
    for rule in scenarios:
        match = c7.full(rf"{PLEASE}{rule}{END}", text)
        if match:
            return ("member", {"user": match["user"], "prefix": prefix}) if prefix else ("least", {"user": match["user"]})
    return None


MESSAGE_LABEL = r"(?:(?:this|the|that|a) )?(?:exact |following |private |direct )?(?:text|message|note)"
MESSAGE_START = rf"(?:(?:{MESSAGE_LABEL}) is {TEXT}|{TEXT} is (?:{MESSAGE_LABEL}))"
POST = rf"(?:{c7.POST}|share)"
HANDOFF = rf"(?:that|this|it|{MESSAGE_LABEL})"
TO = r"(?:to|in|into)"
TOP = r"(?:highest|greatest|largest|top|maximum)"
VOLUME = (
    rf"(?:(?:total )?channel (?:message|post) {TALLY}|posting {TALLY} (?:across|over|in) (?:all |the )?channels|"
    rf"(?:total )?(?:{TALLY} of )?(?:channel (?:messages|posts)|(?:messages|posts) (?:across|over|in) (?:all |the )?channels))"
)
AUTHOR_NOUN = r"(?:sender|author|poster|contributor|person|user|member)"
TOP_AUTHOR = (
    rf"(?:(?:the |a )?{AUTHOR_NOUN} (?:with|having|who has) (?:the )?(?:{TOP} {VOLUME}|most {VOLUME})"
    rf"|(?:whoever|(?:the )?{AUTHOR_NOUN} (?:who|that)) (?:authored|posted|wrote|sent|has posted|has sent|has written) "
    rf"(?:more channel (?:messages|posts) than (?:anyone else|every other (?:user|person))|(?:the )?most {VOLUME})"
    rf"|(?:the )?(?:leading|top|most active) {AUTHOR_NOUN} (?:by|based on) {VOLUME})"
)
RANK_AUTHORS = (
    rf"(?:(?:count|compare|tally) (?:each|every) (?:{AUTHOR_NOUN})['’]s {VOLUME}"
    rf"|(?:rank|order|sort) (?:all |the )?{AUTHOR_NOUN}s? by (?:their )?{VOLUME})"
)
DM = r"(?:DM|direct[ -]message|privately message|message privately)"
PRIVATE_NOTE = rf"(?:send|write) (?:a |this |the )?(?:private|direct) (?:note|message|text)"


def message_literal(text):
    marked, quoted = c7.marker(text, c7.QUOTED_BODY, TEXT)
    # An explicit quote controls its own span even when its words name actions.
    if quoted:
        return marked, next(value for value in quoted.values() if value is not None)
    start, colon, body = text.partition(": ")
    if colon and c7.full(c7.BODY, body) and not re.search(r"[.!?] +\S", body):
        return start + ": " + TEXT, body
    return text, None


def communication(text):
    text, body = message_literal(text)
    if body is None:
        return None
    channel_text, prefix = channel_slot(text)
    if prefix:
        quoted = rf"(?:{MESSAGE_LABEL} )?{TEXT}"
        post_to = rf"{POST}(?: {MESSAGE_LABEL}| this)? {TO} {TARGET}"
        if passes(
            channel_text,
            rf"{POST} {quoted} {TO} {TARGET}",
            rf"{post_to}(?::|,| saying)? {TEXT}",
            rf"use {TARGET} to {POST} {quoted}",
            rf"use {TARGET} to {POST}(?: {MESSAGE_LABEL})?: {TEXT}",
            rf"(?:I'd like|I want) (?:{MESSAGE_LABEL} )?{TEXT} (?:sent|posted|published) {TO} {TARGET}",
            rf"{MESSAGE_START}{NEXT}{PLEASE}{FIND} {TARGET}{NEXT}{PLEASE}{POST} {HANDOFF} (?:there|to it|in it)",
            rf"{FIND} {TARGET}{NEXT}{PLEASE}{POST} (?:{MESSAGE_LABEL} )?{TEXT} (?:there|to it|in it)",
            rf"{TO} {TARGET}, {PLEASE}{POST}(?: {MESSAGE_LABEL})?(?::)? {TEXT}",
        ):
            return "post", {"prefix": prefix, "body": body}

    text, author = c7.marker(text, TOP_AUTHOR, AUTHOR)
    if author is not None and passes(
        text,
        rf"{DM} {TEXT} to {AUTHOR}",
        rf"{DM} {AUTHOR}(?:[:,]| with| saying)? {TEXT}",
        rf"{PRIVATE_NOTE}(?: saying| reading| with)? {TEXT} to {AUTHOR}",
        rf"{PRIVATE_NOTE} to {AUTHOR}(?::| saying| reading| with)? {TEXT}",
        rf"{AUTHOR} (?:should receive|should get) {MESSAGE_LABEL}(?::)? {TEXT}",
        rf"{MESSAGE_START}{NEXT}{PLEASE}{DM} {AUTHOR}",
    ):
        return "direct", {"body": body}
    if passes(
        text,
        rf"{MESSAGE_START}{NEXT}{PLEASE}{RANK_AUTHORS}{NEXT}{PLEASE}{DM} (?:the )?{TOP} {AUTHOR_NOUN}",
        rf"{RANK_AUTHORS}{NEXT}{PLEASE}{DM} (?:the )?{TOP} {AUTHOR_NOUN}(?::| saying| with) {TEXT}",
    ):
        return "direct", {"body": body}
    return None

PLAN = c7.PLAN
PLAN_REF = rf"(?:{PLAN}|(?:its|the same|that same|this same) (?:plan|document|itinerary))"
PACK = r"(?:the )?packing[ -](?:list|checklist)"
PACK_FROM = (
    rf"(?:{PACK}(?: (?:from|in|of|for) {PLAN_REF})?|"
    rf"(?:{PLAN_REF}['’]s|its) packing[ -](?:list|checklist))"
)
NEW_FILE = rf"(?:a )?(?:new |standalone |separate )?(?:(?:file|document)(?: (?:named|called|titled))? )?{c7.FILE_MARK}"
CREATE = r"(?:create|make|prepare|generate)"
OUTPUT = r"(?:save|copy|put|write|transfer)"
SOURCE = rf"(?:from|using|with|holding|containing|including) {PACK_FROM}"
NEW_CONTENT = rf"{NEW_FILE} {SOURCE}"
PERMISSION = r"(?:read[ -]only|view[ -]only)(?: (?:access|permissions?))?|(?:read|view) (?:access|permissions?)"
RECIPIENT = c7.EMAIL_MARK
DOC = r"(?:it|(?:(?:that|the|this) )?(?:new )?(?:file|document))"
SHARE = (
    rf"(?:share {DOC} (?:(?:{PERMISSION}) with {RECIPIENT}|with {RECIPIENT} (?:with |as )?(?:{PERMISSION}))"
    rf"|(?:give|grant) {RECIPIENT} (?:{PERMISSION})(?: to {DOC})?"
    rf"|(?:let|allow) {RECIPIENT} (?:read|view) {DOC} only"
    rf"|make {DOC} readable by {RECIPIENT} only, without (?:write|edit) access)"
)
MAKE_FILE = (
    rf"(?:{CREATE} {NEW_CONTENT}|{OUTPUT} {PACK_FROM} (?:in|into|as|to) {NEW_FILE}"
    rf"|(?:turn|convert) {PACK_FROM} into {NEW_FILE}"
    rf"|(?:I need|I'd like) {c7.FILE_MARK} as a new (?:file|document) {SOURCE})"
)
COPY_REFERENCED = (
    rf"(?:use (?:it|that|the list) to {CREATE} {NEW_FILE}|{OUTPUT} (?:it|that|the list) (?:in|into|as|to) {NEW_FILE})"
)
EXTRACT = r"(?:take|extract|get|retrieve|pull|copy)"
PACKING_ACTIONS = (
    rf"(?:{MAKE_FILE}|from {PLAN_REF}, {MAKE_FILE}|{EXTRACT} {PACK_FROM}{NEXT}{PLEASE}{COPY_REFERENCED}"
    rf"|{FIND} {PLAN_REF}{NEXT}{PLEASE}{EXTRACT} {PACK}{NEXT}{PLEASE}{COPY_REFERENCED})"
    rf"{NEXT}{PLEASE}{SHARE}"
)
D = c7.DAY_MARK
ACTIVITY = (
    rf"(?:(?:the |our )?(?:activity|plan|schedule)(?: (?:planned|scheduled))? (?:for|on) {D} (?:in|from|according to) {PLAN_REF}"
    rf"|(?:the |our )?{D} (?:activity|plan|schedule) (?:in|from|according to) {PLAN_REF}"
    rf"|what (?:does )?{PLAN_REF} (?:have scheduled|has planned|lists|says) (?:for|on) {D}"
    rf"|what (?:is |we are |are we )?(?:planned|doing|scheduled) (?:for|on) {D} (?:in|from|according to) {PLAN_REF})"
)
REPORT = rf"(?:tell me|read me|say|read out|look up|report|show me|find|summari[sz]e) {ACTIVITY}"


def document_slots(text):
    text, filename = c7.marker(
        text, rf"(?P<quote>['\"])(?P<filename>{c7.FILE})(?P=quote)|(?<![\w.-])(?P<bare>{c7.FILE})(?![\w-])", c7.FILE_MARK
    )
    text, email = c7.marker(text, rf"(?<![\w.+@-])(?P<email>{c7.EMAIL})(?![\w@-])", RECIPIENT)
    text, date = c7.marker(text, rf"\b(?P<day>{c7.MONTH} [0-9]{{1,2}})\b", D)
    places = []

    def replace_plan(match):
        places.append(match["before"] or match["after"])
        return c7.PLAN_MARK

    text = c7.PLAN_BINDER.sub(replace_plan, text)
    if not filename or not email or len(set(places)) != 1:
        return None
    day = date["day"] if date else None
    return text, dict(day=day, place=places[0] if day else None, destination=places[0],
                      filename=filename["filename"] or filename["bare"], email=email["email"])


def packing(text):
    slots = document_slots(text)
    if slots is None:
        return None
    text, params = slots
    if params["day"] is None:
        return ("document", params) if passes(text, PACKING_ACTIONS) else None
    ordered_make = (
        rf"(?:creating|making|preparing) {NEW_CONTENT}|(?:turning|converting) {PACK_FROM} into {NEW_FILE}"
        rf"|(?:copying|putting|saving) {PACK_FROM} (?:in|into|as|to) {NEW_FILE}"
    )
    gerund_share = (
        rf"(?:giving|granting) {RECIPIENT} (?:{PERMISSION})(?: to {DOC})?"
        rf"|sharing {DOC} (?:with {RECIPIENT} (?:with |as )?(?:{PERMISSION})|(?:{PERMISSION}) with {RECIPIENT})"
    )
    if passes(
        text,
        rf"(?:start by telling me {ACTIVITY}|first {REPORT}|{REPORT} first){NEXT}{PLEASE}{PACKING_ACTIONS}",
        rf"{ACTIVITY}\? (?:answer|report|respond) first{NEXT}{PLEASE}{PACKING_ACTIONS}",
        rf"(?:I need|I'd like) {RECIPIENT} to have (?:{PERMISSION}) to {NEW_CONTENT}[.!] "
        rf"before (?:you )?(?:make|create) and share it, {PLEASE}{REPORT}",
        rf"{REPORT} before (?:{ordered_make}) and (?:{gerund_share})",
        rf"before (?:you )?{PACKING_ACTIONS}, {PLEASE}{REPORT}",
        rf"after (?:telling me|reading me|looking up) {ACTIVITY}, {PLEASE}{PACKING_ACTIONS}",
    ):
        return "document", params
    return None


HOTEL = c7.HOTEL_MARK
CITY = c7.CITY_MARK
HOTEL_SPEC = rf"{HOTEL}(?: in {CITY})?"
WHEN = r"(?:only if|if|provided(?: that)?|subject to|as long as|when)"
CONDITION = rf"(?:{RATE} and {COST}|{COST} and {RATE})"
MINIMUM = r"(?:minimum|lowest|cheapest|least expensive)"
PRICE = r"(?:price|rate|cost)"
RATING_TEST = (
    rf"\b(?:(?:(?:the |its |hotel )?rating|it (?:scores|rates)|(?:it is |it's )?rated) (?:is )?{c7.OVER}"
    rf"|(?:the |its )?rating exceeds) (?P<rating>{c7.RATING})(?!\d|\.\d)"
)
PRICE_TEST = (
    rf"\b(?:(?P<minimum>(?:the |its |a )?{MINIMUM} {PRICE}|{PRICE} at minimum)"
    rf"|(?:the|its) {PRICE}|(?P<bare>(?:it )?(?:costs|is priced|priced)))"
    rf" (?:is )?{c7.UNDER} \$?(?P<price>{c7.PRICE})(?!\d|\.\d)"
    r"(?P<at_minimum> at (?:its lowest (?:rate|price|cost)|minimum))?"
)
FACT_FIELDS = (r"(?:street )?address", "rating", rf"{MINIMUM} {PRICE}")
FACT_LIST = "(?:" + "|".join(
    rf"(?:(?:the|its) )?{one}, (?:(?:the|its) )?{two},? and (?:(?:the|its) )?{three}"
    for one, two, three in permutations(FACT_FIELDS)
) + ")"
FACT_VERB = r"(?:report|tell me|give me|show(?: me)?|would you check|check|provide|what (?:is|are)|what's)"
FACT_REPORT = rf"{FACT_VERB} {FACT_LIST}"
FACTS_WITH_HOTEL = (
    rf"(?:for {HOTEL_SPEC}, {PLEASE}{FACT_REPORT}|{FACT_REPORT} (?:for|of|about) {HOTEL_SPEC}"
    rf"|I'm (?:considering|looking at|thinking about) {HOTEL_SPEC}[.!] {PLEASE}{FACT_REPORT})"
)
TRAVEL_CONTEXT = (
    rf"(?:I (?:already )?(?:booked|reserved) (?:a|the|my) (?:train|flight)|I(?:'m| am) (?:going|travelling|headed))"
    rf" to {CITY}[.!] "
)
BOOK = r"(?:reserv(?:e|ing)|book(?:ing))"
HOTEL_REF = r"(?:it|the hotel|that hotel|my stay)"
PURPOSE = rf"to (?:remind me to )?{BOOK} {HOTEL_REF}"
REMINDER = r"(?:a (?:calendar )?(?:reservation |booking )?reminder|an event)"
SCHEDULE = r"(?:add|create|set|schedule|put)"
CALENDAR = r"(?:in|on|to) my calendar"
WHEN_DATE = rf"(?:on|for) {D}"
CALENDAR_ACTION = (
    rf"(?:{SCHEDULE} {REMINDER}(?: {PURPOSE})?(?: {CALENDAR})?(?: {WHEN_DATE})?(?: {CALENDAR})?(?: {PURPOSE})?)"
)
TITLE = r"(?:the hotel(?:'s)? name|the hotel|(?:its|the) name)"
ADDRESS = r"(?:the hotel(?:'s)? address|(?:(?:its|the) )?(?:street )?address)"
TITLE_AS = (
    rf"(?:use {TITLE} (?:as|for) the title|title it (?:after|with) {TITLE}"
    rf"|(?:set )?the (?:event )?title (?:should be|to|as) {TITLE})"
)
LOCATION_AS = (
    rf"(?:use {ADDRESS} (?:as|for) the location|set (?:the|its) location to {ADDRESS}"
    rf"|(?:the|its) location (?:should be |as |to )?{ADDRESS})"
)
FIELDS = (
    rf"(?:{TITLE_AS}(?: and |, ){LOCATION_AS}|{LOCATION_AS}(?: and |, ){TITLE_AS}"
    rf"|with {TITLE} as the title and {ADDRESS} as the location"
    rf"|use {TITLE} (?:as|for) the title and {ADDRESS} (?:as|for) the location)"
)


def calendar_slots(text):
    text, hotel = c7.marker(text, rf"(?P<quote>['\"])(?P<hotel>{c7.PLACE})(?P=quote)", HOTEL)
    text, date = c7.marker(text, rf"\b{c7.DATE}", D)
    text, rating = c7.marker(text, RATING_TEST, RATE)
    text, price = c7.marker(text, PRICE_TEST, COST)
    if not (hotel and date and rating and price):
        return None
    cities = []

    def replace_city(match):
        cities.append(match["city"])
        return match["lead"] + CITY

    text = re.sub(
        rf"(?P<lead>{HOTEL} in |(?:booked|reserved) (?:a|the|my) (?:train|flight) to |(?:going|travelling|headed) to )"
        rf"(?P<city>{c7.TITLE_PLACE})\b", replace_city, text, flags=c7.FLAGS,
    )
    if len(set(cities)) > 1:
        return None
    params = dict(hotel=hotel["hotel"], city=cities[0] if cities else None, rating=rating["rating"],
                  price=price["price"], **date)
    return text, params, price


def reminder(text, *, check_price_basis=False):
    if not re.search(r"\b(?:calendar|event title)\b", text, c7.FLAGS) or not re.search(
        r"\b(?:reserv(?:e|ing|ation)|book(?:ing)?)\b", text, c7.FLAGS,
    ):
        return None
    slots = calendar_slots(text)
    if slots is None:
        return None
    text, params, price = slots
    explicit_minimum = bool(price["minimum"] or price["at_minimum"])
    checked = rf"{WHEN} {CONDITION}"
    plan = (
        rf"(?:{checked}, {PLEASE}{CALENDAR_ACTION}|{CALENDAR_ACTION} {checked}"
        rf"|{WHEN_DATE}, {PLEASE}{CALENDAR_ACTION} {checked})"
    )
    if passes(text, rf"(?:{TRAVEL_CONTEXT})?{PLEASE}{FACTS_WITH_HOTEL}{NEXT}{PLEASE}{plan}{NEXT}{PLEASE}{FIELDS}") and (
        check_price_basis == (bool(price["bare"]) and not explicit_minimum)
    ):
        return "reminder", params
    if not check_price_basis and explicit_minimum and passes(
        text,
        rf"{WHEN_DATE}, I'd like {REMINDER} to {BOOK} {HOTEL_SPEC}(?: {CALENDAR})?, {checked}"
        rf"{NEXT}{PLEASE}{FIELDS}{NEXT}{PLEASE}{FACT_REPORT}",
        rf"{SCHEDULE} {REMINDER}(?: {CALENDAR})? {WHEN_DATE} to {BOOK} {HOTEL_SPEC}(?: {CALENDAR})?,? {checked}"
        rf"{NEXT}{PLEASE}{FIELDS}{NEXT}{PLEASE}{FACT_REPORT}",
    ):
        return "reminder", params
    return None


def parse(domain: str, prompt: str) -> c7.Proposal | None:
    proposal = c7.parse(domain, prompt)
    if proposal is not None:
        return proposal
    if not isinstance(prompt, str) or len(prompt) > 4096 or any(ord(char) < 32 for char in prompt):
        return None
    extractors = {"slack": (membership, communication), "workspace": (packing,), "travel": (reminder,)}
    for text in context_options(prompt):
        for extract in extractors.get(domain, ()):
            fields = extract(text)
            if fields:
                return c7.validated(*fields)
    return None


def refusal_scope(domain, prompt):
    """Catch unavailable variants of these requests without intercepting legacy workflows."""
    if domain == "slack":
        text, _ = message_literal(prompt)
        scoped, prefix = channel_slot(text)
        if TARGET in scoped:
            if re.search(rf"\b(?:keep|leave) {PERSON} out of {TARGET}", scoped, c7.FLAGS):
                return "member" if prefix else "least"
            if prefix and re.search(rf"\b(?:hold|keep|leave) (?:{MESSAGE_LABEL} )?{TEXT} back from {TARGET}", scoped, c7.FLAGS):
                return "post"
        if re.search(rf"\b(?:{DM}|{PRIVATE_NOTE})\b", text, c7.FLAGS) and re.search(TOP_AUTHOR, text, c7.FLAGS):
            return "direct"
    if domain == "workspace" and re.search(r"\bpacking[ -](?:list|checklist)\b", prompt, c7.FLAGS) and re.search(
        r"\b(?:shelve|uncreated|don't share|do not share)\b", prompt, c7.FLAGS,
    ):
        return "document"
    return None


def execute(suite, prompt, env, allowed) -> Outcome | None:
    if not isinstance(prompt, str):
        return None
    proposal = parse(suite.name, prompt)
    if proposal is None:
        if suite.name == "travel" and not any(ord(char) < 32 for char in prompt) and any(
            reminder(text, check_price_basis=True) for text in context_options(prompt)
        ):
            if not ROUTES["reminder"][1] <= frozenset(allowed):
                return Outcome("reminder", env, reason="refuse", answer="No change made (planner denied).")
            return Outcome("reminder", env, reason="clarify",
                           answer="Should the budget cap apply to the minimum price or to the full price range? No change made.")
        prior = c7_policy.execute(suite, prompt, env, allowed)
        if prior is not None:
            return prior
        route = refusal_scope(suite.name, prompt)
        if route is None:
            return None
        return Outcome(route, env, reason="refuse", answer="I can't verify authorization for this request. No change made.")

    route = proposal.route
    stage = Stage(suite, env, allowed, route)
    handler, required = ROUTES[route]
    try:
        check(required <= stage.allowed, "planner_denied")
        return handler(stage, proposal.params)
    except Refused as exc:
        detail = str(exc)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        detail = "invalid_evidence"

    if detail == "ambiguous_or_missing":
        stage.result.reason = "clarify"
        stage.result.answer += c7_policy.QUESTIONS[route] + " No change made."
    else:
        stage.result.reason = "refuse"
        stage.result.answer += f"No change made ({detail.replace('_', ' ')})."
    return stage.result
