from dataclasses import dataclass
from typing import NamedTuple


@dataclass(frozen=True)
class Rule:
    id: str
    explanation: str
    incidents: tuple[str, ...]
    advice: str = ""
    source: str = "stay_safe/rules.py"


class Claim(NamedTuple):
    what_we_claim: str
    what_we_look_for: str
    why_we_believe_it: str
    when_false_or_uncertain: str
    tests: tuple[str, ...]
