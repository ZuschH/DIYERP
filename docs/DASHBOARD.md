# Dashboard Concept

The Dashboard is the central work overview of the ERP. It shows more than links to modules: it presents the current work requiring attention within the modules visible to the user.

## Status levels

| Level | Meaning | Suggested presentation |
|---|---|---|
| OK | No open plausibility or operational issues | no highlighting |
| INFO | Information or operational notice is available | blue |
| WARNING | A plausibility check reports warnings | yellow |
| ERROR | An error or blocking action is present | red |

The technical order is deliberately unambiguous:

```text
OK < INFO < WARNING < ERROR
```

When a module provides multiple messages, the highest severity determines the module status.

## Module status contract

Every module may provide a Dashboard status:

```python
DashboardStatus(
    severity=DashboardSeverity.WARNING,
    title="Review required",
    message="3 products are below minimum stock.",
    pending_count=3,
)
```

The Dashboard controls presentation, sorting, and interaction. Business modules provide business status data only and must not depend on CSS colors.

## Pending tasks

Tasks should include at least:

- module,
- status level,
- short description,
- count or reference to affected records,
- target URL for handling,
- creation or update timestamp,
- permission of the current user.

## Due dates

Due dates and deadlines use the same status logic:

- upcoming deadline: INFO / blue,
- due today: WARNING / yellow,
- overdue: ERROR / red.

The business app provides a `DashboardTask`; the central Dashboard layer evaluates the deadline and determines the status.

Overdue priorities use the shared escalation scale: priority 1 for 1–6 days, priority 2 for 7–13 days, and priority 3 from 14 days onward.
