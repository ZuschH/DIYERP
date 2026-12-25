# AddOn Rules

AddOns are optional extensions of the ERP Framework. They use the existing framework interfaces and must not modify the core directly.

## Dashboard status

Every AddOn may register status messages. A message should provide:

- a clear US-English message,
- a severity and priority,
- an optional count of affected elements,
- an optional due date,
- an optional target URL for the affected record.

Multiple messages are supported and are sorted by descending priority.

## Time-based rules

Overdue work uses the shared escalation function:

- 1–6 days overdue: priority 1,
- 7–13 days overdue: priority 2,
- 14 or more days overdue: priority 3.

AddOns may extend this classification, but should preserve the shared baseline.

## User interaction

Status cards support a context menu. With only a few messages, entries are shown directly. With many messages, a summary action opens a searchable dialog. Each message may navigate directly to its affected record.

## Integration requirements

AddOns must be registered through the module definition, use dedicated permissions, and provide their own migrations, tests, and documentation. All technical documentation is written in US-English.

## Shared UX contract

AddOns must use the framework's shared tile, status, breadcrumb, search, form, and detail-view conventions. Their dashboard tiles must support compact view, the dedicated drag handle, browser-persisted ordering, and highlighted drop targets. Status messages must remain individually actionable and must link to affected records where possible.

AddOns that expose searchable records must register a `SearchDefinition` with searchable fields, permission requirements, a localized module label, and a direct detail URL.
