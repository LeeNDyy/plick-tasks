from dataclasses import dataclass
from enum import Enum


class Status(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    NOT_EVALUATED = "not_evaluated"


@dataclass(frozen=True)
class Check:
    name: str
    status: Status
    evidence: str


def summarize(checks):
    rows = list(checks)
    overall = Status.FAIL if any(x.status is Status.FAIL for x in rows) else (
        Status.NOT_EVALUATED if any(x.status is Status.NOT_EVALUATED for x in rows) else Status.PASS
    )
    return {"status": overall.value, "checks": [x.__dict__ | {"status": x.status.value} for x in rows]}

