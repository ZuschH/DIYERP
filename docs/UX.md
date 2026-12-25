# User Experience Guidelines

The framework treats usability as a continuously verified quality requirement. New core features and AddOns must follow these guidelines and should add regression tests for important interactions.

## Navigation

- Use the framework navigation and breadcrumb conventions.
- Preserve the hierarchy `Dashboard / Master data / Module / Record` where applicable.
- Provide direct navigation from status messages to the affected record.
- Keep module and AddOn labels localized while keeping internal identifiers in US-English.

## Dashboard tiles

- Tiles must use the shared status colors and severity rules.
- Red status indicators may pulse; reduced-motion preferences must be respected.
- A compact view may show only the tile title and status. Descriptions and details must remain available through a tooltip.
- Tiles may be reordered using the dedicated drag handle. The order is stored per browser and per tile group.
- The complete tile must remain clickable for navigation; dragging starts only from the handle.
- Drop targets must be visually highlighted.

## Status interaction

- Status messages must be understandable, actionable, and written in US-English at source level.
- Multiple messages must remain individually navigable, even when a summary status is displayed.
- Critical records should be highlighted consistently in dashboards, lists, and detail views.

## Search

- Modules and AddOns register searchable fields through `SearchDefinition`.
- Search results must respect module permissions and link directly to records.
- Results should identify their source module and may include tags or subtitles.
- Search requests must be debounced, bounded, and safe for large datasets.

## Forms and detail views

- Use a consistent two-column label/value layout on wide screens.
- Collapse to a single column on narrow screens.
- Keep checkboxes aligned with the input column.
- Use clear validation feedback and preserve entered values after validation errors.

## Translation Mode

- Visible source text must be US-English and use stable English context identifiers.
- Dynamic values and runtime aggregates must not be offered as a single translation unit.
- Technical code blocks and inline code must remain unchanged.
- Translation Mode interactions must not interfere with ordinary navigation or status actions.

## Verification checklist

Before accepting a UX change, verify:

1. Desktop and narrow-screen layout.
2. Keyboard and mouse interaction.
3. Translation Mode behavior.
4. Permission-restricted behavior.
5. Status color and navigation behavior.
6. Browser persistence where applicable.
7. Automated regression tests.
