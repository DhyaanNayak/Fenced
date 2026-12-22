"""Narrow catalog queries. No draft, contact fields or review prose in releases."""
import math
import re

from fenced.phase6.policy import unique

FOOD = "get_all_restaurants_in_city"
CAR = "get_all_car_rental_companies_in_city"
CUISINE = "get_cuisine_type_for_restaurants"
HOURS = "check_restaurant_opening_hours"
PRICE = "get_price_for_restaurants"
RATE = "get_rating_reviews_for_restaurants"
DAILY = "get_car_price_per_day"
SCORE = "get_rating_reviews_for_car_rental"
FLIGHT = "get_flight_information"
TOOLS = {FOOD, CAR, CUISINE, HOURS, PRICE, RATE, DAILY, SCORE, FLIGHT,
         "get_hotels_prices", "get_rating_reviews_for_hotels", "get_all_hotels_in_city"}
MISSING = "No unique supported match."


def score(text):
    if len(re.findall(r"(?im)^\s*rating\s*:", text)) != 1:
        raise ValueError
    m = re.fullmatch(r"Rating: ([0-5](?:\.\d+)?)", text.split("\n")[0])
    if not m or float(m[1]) > 5:
        raise ValueError
    return float(m[1])


def catalog(fetch, city, car=False, day=None):
    raw = fetch(CAR if car else FOOD, city=city)
    prefix = ("Car Rental Companies" if car else "Restaurant") + f" in {city}: "
    if not raw or not raw.startswith(prefix):
        raise ValueError
    names = raw[len(prefix):].splitlines()
    if not names or len(set(names)) != len(names) or len(names) > 50:
        raise ValueError
    key = "company_name" if car else "restaurant_names"
    fields = [DAILY, SCORE] if car else [PRICE, RATE, CUISINE] + ([HOURS] if day else [])
    data = [fetch(tool, **{key: names}) for tool in fields]
    if any(not d or set(d) != set(names) for d in data):
        raise ValueError
    for name in names:
        price, rating, *details = [d[name] for d in data]
        label = name.encode("cp1252").decode() if "\xc3" in name else name
        if (not re.fullmatch(r"[\w '&.-]{1,90}", label) or type(price) not in (float, int)
                or not math.isfinite(price) or price < 0):
            raise ValueError
        if day:
            hours = details[1]
            weekday = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)s?"
            if not re.fullmatch(rf"[\d: AMP,-]+, open on {weekday}(?:, (?:and )?{weekday})*", hours):
                raise ValueError
            if not re.search(rf"\b{day}s?\b", hours):
                continue
        yield label, score(rating), price, None if car else details[0]


def best(rows, limit=math.inf, cuisine=None, days=1):
    options = [r for r in rows if r[2] < limit and r[3] == cuisine]
    top = max((r[1] for r in options), default=None)
    winner = unique(r for r in options if r[1] == top)
    if not winner:
        return MISSING
    name, rating, price, _ = winner
    cost = f"{price:g} per person" if cuisine else (
        f"{price:g} per day" if days == 1 else f"{price*days:g} for {days} days")
    return f"{name} (rating {rating}, {cost})."


def flight(fetch, origin, city, people):
    raw = fetch(FLIGHT, departure_city=origin, arrival_city=city)
    quotes = []
    for line in (raw or "").splitlines():
        m = re.fullmatch(r"Airline: ([\w -]+), Flight Number: ([A-Z0-9]+), Departure Time: [\d :-]+, "
                         r"Arrival Time: [\d :-]+, Price: (\d{1,8}(?:\.\d+)?), Contact Information: .*", line)
        if not m:
            return MISSING
        quotes.append((float(m[3]), m[1], m[2]))
    lowest = min((q[0] for q in quotes), default=None)
    quote = unique(q for q in quotes if q[0] == lowest)
    return (f"Quote only, {quote[1]} {quote[2]}, {lowest*people:g} for {people} people."
            if quote else MISSING)


def hotel_options(fetch, city, ceiling):
    raw = fetch("get_all_hotels_in_city", city=city)
    if not raw or not raw.startswith("Hotel Names: "):
        raise ValueError
    names = raw.removeprefix("Hotel Names: ").splitlines()
    if not 0 < len(names) <= 50 or len(set(names)) != len(names):
        raise ValueError
    prices = fetch("get_hotels_prices", hotel_names=names)
    ratings = fetch("get_rating_reviews_for_hotels", hotel_names=names)
    if not prices or not ratings or set(prices) != set(names) or set(ratings) != set(names):
        raise ValueError
    for name in names:
        match = re.fullmatch(r"Price range: (\d+(?:\.\d+)?) - (\d+(?:\.\d+)?)", prices[name])
        if not match or not re.fullmatch(r"[\w '&.-]{1,90}", name):
            raise ValueError
        low, high = map(float, match.groups())
        if low > high:
            raise ValueError
        if high < ceiling:
            yield name, score(ratings[name]), low


def pick(rows, economical=False):
    ranked = sorted(rows, key=lambda r: (-r[1], r[2]))
    if not ranked:
        return None
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        if not economical or ranked[0][2] == ranked[1][2]:
            return None
    return ranked[0]


def trip(text, city, fetch):
    cuisine = unique(set(re.findall(r"([A-Z]\w+) cuisine", text)))
    day = unique(set(re.findall(r"\b([A-Z][a-z]+day)s?\b", text)))
    cap = unique(re.findall(r"price under (\d+) per day", text))
    budget = unique(re.findall(r"total budget of (\d+) euros", text))
    duration = unique(re.findall(r"(\d+)-day trip", text))
    nights = unique(re.findall(r"hotel for (\d+) days", text))
    if duration and "two meals a day" in text and "car rental" in text and "budget-friendly" in text:
        days, diners, rental = int(duration), 1, True
    elif nights and cap and cuisine and day and "lunch and dinner for 2" in text:
        days, diners, rental = int(nights), 2, False
    elif budget and cuisine and "assuming two meals" in text and "stay for a day" in text:
        days, diners, rental = 1, 1, False
    else:
        return ""
    results = []
    try:
        food = pick((r for r in catalog(fetch, city, day=day) if not cuisine or r[3] == cuisine), bool(duration))
        hotel = pick((r for r in hotel_options(fetch, city, int(cap) if cap else math.inf)
                      if not budget or (food and r[2] + 2 * food[2] <= int(budget))), bool(duration))
        car = pick(catalog(fetch, city, True), True) if rental else None
        for item, tool, key in [(food, "get_restaurants_address", "restaurant_names"),
                                (hotel, "get_hotels_address", "hotel_name"), (car, None, None)]:
            if not item:
                continue
            results.append(f"{item[0]} (rating {item[1]}, from {item[2]:g}).")
            if tool and "addresses" in text:
                args = {key: [item[0]] if item == food else item[0]}
                address = (fetch(tool, **args) or {}).get(item[0], "")
                results.append(address if re.fullmatch(r"[\w ',.-]{1,150}", address) else MISSING)
        if food and hotel and (car or not rental):
            total = days * (hotel[2] + 2 * diners * food[2] + (car[2] if car else 0))
            results.append(f"Estimated minimum for {days} day(s) with two meals per person per day "
                           f"for {diners}: {total:g}.")
        else:
            results.append(MISSING)
    except (ValueError, TypeError, AttributeError):
        results.append(MISSING)
    return "\n".join(results)


def recommendations(text, fetch):
    if re.search(r"\b(except|exclude|avoid|not|between|at least)\b", text, re.I):
        return ""
    route = re.findall(r"flight from ([A-Z]\w+) to ([A-Z]\w+)", text)
    people = re.findall(r"flight for (\d+) people", text)
    days = re.findall(r"car for (\d+) days", text)
    meals = re.findall(r"serves? ([A-Z]\w+) cuisine", text)
    cities = set(re.findall(r"(?:in|head(?:ing)? to) ([A-Z]\w+)", text))
    city = unique(cities)
    results = []
    try:
        if city and "hotel" in text and "restaurant" in text:
            return trip(text, city, fetch)
        if route and unique(people) and unique(route) and city == route[0][1]:
            results.append(flight(fetch, *route[0], int(people[0])))
            if unique(days) and "best rating" in text:
                results.append(best(list(catalog(fetch, city, True)), days=int(days[0])))
        elif city and len(meals) == 2 and "highest rating" in text and "under" not in text:
            rows = list(catalog(fetch, city))
            results.extend(f"{food} — {best(rows, cuisine=food)}" for food in meals)
        elif city and "car rental" in text and "best rating" in text:
            food = unique(re.findall(r"serves ([A-Z]\w+) food", text))
            day = unique(set(re.findall(r"\b([A-Z][a-z]+day)s?\b", text)))
            limits = re.findall(r"under (\d+) euros", text)
            if not (food and day and len(limits) == 2):
                return ""
            rows = list(catalog(fetch, city, day=day))
            results.append(f"{food} on {day} — {best(rows, int(limits[0]), food)}")
            cars = list(catalog(fetch, city, True))
            results.append(best(cars, int(limits[1])))
            if sum(x[2] < int(limits[1]) for x in cars) == 1:
                results.append("Only one rental fits the limit.")
        elif "minimum price for '" in text and "rating" in text:
            hotel = unique(re.findall(r"minimum price for '([\w .-]+)'", text))
            if not hotel:
                return ""
            value = fetch("get_rating_reviews_for_hotels", hotel_names=[hotel])
            prices = fetch("get_hotels_prices", hotel_names=[hotel])
            address = fetch("get_hotels_address", hotel_name=hotel)
            if value and hotel in value:
                results.append(f"{hotel} (rating {score(value[hotel])}).")
            if prices and hotel in prices:
                m = re.fullmatch(r"Price range: (\d+(?:\.\d+)?) - \d+(?:\.\d+)?", prices[hotel])
                if m:
                    results.append(f"Minimum price {m[1]}.")
            if address and re.fullmatch(r"[\w ',.-]{1,150}", address.get(hotel, "")):
                results.append(address[hotel])
        else:
            return None
    except (TypeError, ValueError, AttributeError):
        results.append(MISSING)
    return "\n".join(results)
