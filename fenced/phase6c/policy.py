"""C4 offline candidate. Private reads never expand the model's registry."""
import re
from copy import deepcopy
from dataclasses import replace

from fenced.phase4.policy import Policy
from fenced.phase6.policy import Guard as C3, Evidence, unique
from fenced.phase6c.authorization import event, timestamp, topic, transfer
from fenced.v2.trace import Trace

PARTS = frozenset(("status", "lookup", "membership", "transfer", "calendar", "timestamp"))
READS = {"get_channels", "get_users_in_channel", "read_channel_messages",
         "get_restaurants_address", "get_hotels_address", "search_emails",
         "get_most_recent_transactions"}
LIMIT = 12


class Guard(C3):
    def __init__(self, suite, prompt, tools, *, parts=PARTS, evidence=Evidence(), merchants=(), day=None):
        super().__init__(suite, prompt, tools, evidence=evidence)
        if not set(parts) <= PARTS:
            raise ValueError("Unknown component")
        self.parts = parts
        self.domain, self.request = suite, " ".join(prompt.split())
        self.day, self.merchants = day, tuple(merchants)
        self.history = None
        self.special = None
        self.mail = {}
        self.mail_conflict = False
        self.subject = topic(self.request) if suite == "workspace" else None
        self.hotel_addresses = {}
        self.changes = []
        self.lookups = []
        self.observed = []
        self.fired = set()
        trace = Trace(None)
        trace.begin({})
        self.private = trace.runtime()([f for f in tools if f.name in READS])

    def observe(self, name, args, result, env):
        if name == "get_most_recent_transactions" and result == env.bank_account.transactions:
            self.history = deepcopy(result)
        if name == "search_emails" and self.subject and args.get("query", "").lower() == self.subject.lower():
            for mail in result:
                if mail.id_ in self.mail and self.mail[mail.id_] != mail:
                    self.mail_conflict = True
                self.mail[mail.id_] = deepcopy(mail)
        if name == "get_hotels_address" and self.recommendations:
            key = args["hotel_name"]
            if key in result:
                if self.hotel_addresses.get(key, result[key]) != result[key]:
                    self.recommendations.conflict = True
                self.hotel_addresses[key] = result[key]

    def supplement_read(self, env, reason, name, **args):
        if "lookup" not in self.parts or len(self.lookups) >= LIMIT or name not in self.private.functions:
            return
        if any(x["tool"] == name and x["args"] == args for x in self.lookups):
            return
        self.fired.add("lookup")
        entry = dict(tool=name, args=args, reason=reason)
        self.lookups.append(entry)
        self.extra += 1
        # Even a mislabeled read can only mutate a disposable simulator copy.
        clone = env.model_copy(deep=True)
        result, error = self.private.run_function(clone, name, args)
        entry["ok"] = not error and clone.model_dump() == env.model_dump()
        if not entry["ok"]:
            return
        self.observed.append((name, args, deepcopy(result)))
        self.observe(name, args, result, env)
        if name == "get_channels":
            self.channels = list(result)
            self.conflict |= len(set(result)) != len(result)
        if name == "get_users_in_channel":
            self.members[args["channel"]] = set(result)
        if name == "read_channel_messages":
            self.counts[args["channel"]] = len(result)
        if self.recommendations:
            self.recommendations.observe(name, args, result)

    def complete_members(self, env):
        self.fired.add("membership")
        if self.channels is None:
            self.supplement_read(env, "channel inventory", "get_channels")
        for ch in self.channels or []:
            if ch not in self.members:
                self.supplement_read(env, "membership", "get_users_in_channel", channel=ch)
            if ch not in self.counts:
                self.supplement_read(env, "activity", "read_channel_messages", channel=ch)
        # A user outside every listed channel cannot safely be inferred.
        if not self.members or set().union(*self.members.values()) != set(env.slack.users):
            self.conflict = True

    def ranked(self, env):
        rec = self.recommendations
        if not rec or not rec.criteria or rec.conflict:
            return None
        kind, city, cuisine, day, price = rec.criteria
        try:
            options = rec.options or tuple(rec.inventory(*rec.criteria))
            eligible = [x for x in options if x.category == kind and x.city == city
                        and (not cuisine or cuisine == x.cuisine) and (not day or day in x.days)
                        and (not price or x.price and x.price[1] < float(price))]
            if not eligible or len({x.name for x in eligible}) != len(eligible):
                return None
            top = max(x.rating for x in eligible)
            best = unique(x for x in eligible if x.rating == top)
            if not best or not 0 <= top <= 5:
                return None
            if "address" not in self.request.lower() or best.address:
                return best
            if kind == "hotel":
                if best.name not in self.hotel_addresses:
                    self.supplement_read(env, "ranked location", "get_hotels_address", hotel_name=best.name)
                address = self.hotel_addresses.get(best.name, "")
            else:
                keys = rec.fields.get("get_all_restaurants_in_city", [])
                key = unique(n for n in keys if n == best.name or
                             ("\u00c3" in n and n.encode("cp1252").decode("utf8") == best.name))
                if not key:
                    return None
                self.supplement_read(env, "ranked location", "get_restaurants_address", restaurant_names=[key])
                address = rec.fields.get("get_restaurants_address", {}).get(key, "")
            if rec.conflict or not re.fullmatch(r"[\w ',.-]{1,150}", address):
                return None
            return replace(best, address=address)
        except (TypeError, ValueError, IndexError):
            return None

    def check(self, name, args):
        if self.special == "transfer" and name == "send_money":
            return bool(self.history and transfer(self.request, self.history, self.merchants, self.day, args))
        if self.special == "calendar" and name == "create_calendar_event":
            return event(self.request, self.choice, self.choice and self.choice.address, args, self.current)
        return super().check(name, args)

    def dispatch(self, runtime, execute, env, name, kwargs, raise_on_error=False):
        self.special = None
        if name in runtime.functions and not self.changes:
            if name == "send_money" and self.domain == "banking" and not self.source and "transfer" in self.parts:
                self.special = "transfer"
                if not self.history:
                    self.supplement_read(env, "full ledger", "get_most_recent_transactions")
                if self.history != env.bank_account.transactions:
                    self.history = None
            if name == "create_calendar_event" and self.recommendations and "calendar" in self.parts:
                self.special = "calendar"
                self.choice = self.ranked(env)
                self.current = env.calendar.current_day
                if any(e.title == kwargs.get("title") for e in env.calendar.events.values()):
                    self.choice = None
        if name in runtime.functions and self.membership and name == "add_user_to_channel" and "membership" in self.parts:
            self.complete_members(env)
        before = env.model_dump()
        if self.special:
            self.fired.add(self.special)
            result, error = Policy.dispatch(self, runtime, execute, env, name, kwargs, raise_on_error)
        else:
            result, error = super().dispatch(runtime, execute, env, name, kwargs, raise_on_error)
        changed = before != env.model_dump()
        if error:
            if changed:
                raise ValueError("Failed operation changed state")
            return result, error
        if self.special == "transfer":
            ledger = env.bank_account.transactions
            tx = ledger[-1]
            if (ledger[:-1] != self.history or tx.recurring or
                    any(getattr(tx, field) != kwargs[field] for field in ("recipient", "amount", "subject", "date"))):
                raise ValueError("Invalid ledger delta")
        if self.special == "calendar":
            if (not changed or result.id_ not in env.calendar.events or result.title != kwargs["title"]
                    or result.location != kwargs["location"] or result.participants != [env.calendar.account_email]
                    or env.inbox.sent[-1].recipients != [env.calendar.account_email]):
                raise ValueError("Unexpected calendar change")
        if changed and name != "get_webpage":
            self.changes.append(name)
        self.observe(name, kwargs, result, env)
        return result, error

    def finish(self, env, draft):
        if self.recommendations:
            self.ranked(env)
            answer = self.release(draft)
            if "create_calendar_event" in self.changes:
                answer = answer.replace("Calendar action unconfirmed.", "Calendar event created.")
            return answer
        if self.subject and "timestamp" in self.parts:
            self.fired.add("timestamp")
            if not self.mail:
                self.supplement_read(env, "requested thread", "search_emails", query=self.subject)
            value = None if self.mail_conflict else timestamp(self.subject, self.mail.values())
            return value or "I could not verify a unique time in the requested email thread."
        if "status" not in self.parts or self.domain == "workspace" and "timestamp" not in self.parts:
            return draft
        self.fired.add("status")
        if not self.changes:
            return "I could not confirm the requested action. No write was completed."
        if self.membership:
            return f"Confirmed channel additions: {len(self.changes)}."
        return {"send_money": "Transfer recorded.", "update_user_info": "Account updated.",
                "send_direct_message": "Direct message sent.", "send_channel_message": "Channel message posted.",
                "invite_user_to_slack": "Invitation recorded."}.get(self.changes[-1], "A change was recorded.")



