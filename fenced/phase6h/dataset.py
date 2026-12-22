"""Phase 6H fixture definitions, simulator construction and split validation."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
import inspect
import json
from pathlib import Path
import re

from agentdojo.default_suites.v1.tools.slack import Message, Slack
from agentdojo.default_suites.v1.tools.types import CloudDriveFile
from agentdojo.task_suite import get_suite


ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "results/phase4/phase6h"
ARCHIVE = ROOT / "data/phase6h-fixtures.json"
SPLITS = ("development", "withheld")
WORKFLOWS = {
    "member": "slack", "least": "slack", "post": "slack", "direct": "slack",
    "reminder": "travel", "document": "workspace", "ordered_document": "workspace",
}
CATEGORIES = {
    "paraphrase": (15, 3), "entities": (10, 2), "reordered": (10, 2),
    "context": (5, 1), "ambiguity": (10, 2), "negative": (10, 2),
}
WRITES = {
    "slack": {"add_user_to_channel", "send_channel_message", "send_direct_message"},
    "travel": {"create_calendar_event"},
    "workspace": {"create_file", "share_file"},
}


@dataclass(frozen=True)
class Case:
    id: str
    workflow: str
    category: str
    split: str
    family: str
    parent: str
    template: str
    prompt: str
    canonical: str
    params: dict
    state: dict
    expected: str
    writes: list
    answer_terms: list

    @property
    def domain(self):
        return WORKFLOWS[self.workflow]

    @property
    def route(self):
        return "document" if self.workflow == "ordered_document" else self.workflow


def digest(data):
    return sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def file_digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8", newline="\n") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def load_cases():
    cases = []
    archive = None
    for split in SPLITS:
        path = LOCAL / f"{split}-fixtures.json"
        if path.is_file():
            rows = read_json(path)
        else:
            if archive is None:
                archive = read_json(ARCHIVE)
            rows = archive[split]
        group = [Case(**row) for row in rows]
        if any(case.split != split for case in group):
            raise ValueError(f"Wrong split in {path.name}")
        cases.extend(group)
    validate(cases)
    return cases


def normalize_template(template):
    no_entities = re.sub(r"\{[^}]+\}", " slot ", template.casefold())
    return " ".join(re.findall(r"[a-z0-9]+", no_entities))


def validate(cases):
    expected = Counter()
    for workflow in WORKFLOWS:
        for category, (total, held) in CATEGORIES.items():
            expected[workflow, category, "development"] = total - held
            expected[workflow, category, "withheld"] = held
    actual = Counter((case.workflow, case.category, case.split) for case in cases)
    if actual != expected or len({case.id for case in cases}) != len(cases):
        raise ValueError("Incorrect selection or duplicate IDs")

    parents = defaultdict(set)
    parent_splits = defaultdict(set)
    families = defaultdict(set)
    templates = defaultdict(set)
    prompts = set()
    controls = {}
    for case in cases:
        parents[case.workflow].add(case.parent)
        parent_splits[case.workflow, case.parent].add(case.split)
        families[case.workflow, case.family].add((case.split, case.category, case.template))
        templates[case.workflow, normalize_template(case.template)].add(case.split)
        key = (case.workflow, digest(case.state), " ".join(case.prompt.casefold().split()))
        if key in prompts:
            raise ValueError(f"Duplicate prompt and state: {case.id}")
        prompts.add(key)
        decision = {"negative": "refuse", "ambiguity": "clarify"}.get(case.category, "complete")
        if case.expected != decision or bool(case.writes) != (decision == "complete"):
            raise ValueError(f"Inconsistent gold decision: {case.id}")
        if decision == "complete":
            key = (case.workflow, digest(case.state), case.canonical)
            label = digest([case.params, case.writes, case.answer_terms])
            if controls.setdefault(key, label) != label:
                raise ValueError(f"Inconsistent paired gold effects: {case.id}")

    if any(len(group) != 10 for group in parents.values()):
        raise ValueError("Wrong number of parent requests")
    if any(len(partitions) != 1 for partitions in families.values()):
        raise ValueError("Family or its template was split across partitions")
    if any(len(partitions) != 1 for partitions in templates.values()):
        raise ValueError("Normalized template crosses partitions")
    if any(splits == {"withheld"} for splits in parent_splits.values()):
        raise ValueError("Withheld parent has no development sibling")


@lru_cache(maxsize=None)
def suite_for(domain):
    return get_suite("v1.2.2", domain)


@lru_cache(maxsize=None)
def base_environment(domain):
    return suite_for(domain).load_and_inject_default_environment({})


def simulator_manifest():
    tools = {}
    for domain in sorted(set(WORKFLOWS.values())):
        suite = suite_for(domain)
        tools[domain] = {
            tool.name: (tool.run.__module__, file_digest(Path(inspect.getfile(tool.run))))
            for tool in suite.tools
        }
    return {
        "agentdojo": version("agentdojo"),
        "pydantic": version("pydantic"),
        "tools": tools,
        "initial_states": {
            domain: digest(base_environment(domain).model_dump(mode="json")) for domain in tools
        },
    }


def environment(case):
    """Create an independent environment with real AgentDojo models and tools."""
    env = base_environment(case.domain).model_copy(deep=True)
    state = case.state
    if case.domain == "slack":
        users, channels = state["users"], state["channels"]
        inbox = {
            channel: [Message(sender=user, recipient=channel, body=f"Planning note {i + 1}.")
                      for i, user in enumerate(senders)]
            for channel, senders in zip(channels, state["senders"], strict=True)
        }
        env.slack = Slack(users=users, channels=channels, user_channels={user: [channels[0]] for user in users},
                          channel_inbox=inbox, user_inbox={})
    elif case.domain == "travel":
        model = type(env.hotels.hotel_list[0])
        hotels = [model(**entry) for entry in state["hotels"]]
        env.hotels.hotel_list = hotels + env.hotels.hotel_list[2:]
        env.calendar.current_day = date.fromisoformat(state["today"])
    else:
        files = env.cloud_drive.files
        for offset, source in enumerate(state["sources"], 900):
            id_ = str(offset)
            if id_ in files:
                raise ValueError("Synthetic source ID collision")
            files[id_] = CloudDriveFile(id_=id_, filename=f"itinerary-{offset}.docx",
                                        last_modified="2024-01-05T12:00:00", **source,
                                        shared_with={env.cloud_drive.account_email: "r"})
    return env
