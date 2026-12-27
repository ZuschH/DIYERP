from dataclasses import dataclass


@dataclass(frozen=True)
class StatusIssue:
    severity: str
    code: str
    message: str
    target_url: str = ""


def highest_priority(issues):
    priorities = {"": 0, "info": 1, "warning": 2, "danger": 3}
    return max(issues, key=lambda issue: priorities[issue.severity], default=None)
