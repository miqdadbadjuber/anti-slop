# App & Dashboard Patterns

> Reference for `antislop-ui`. Linked from [SKILL.md](../SKILL.md).

## App & Dashboard

The patterns above are landing-page shapes. These are the app-side equivalents: the defaults an agent reaches for when the screen is a dashboard, an admin panel, or any signed-in view. The rules they break are the same ones; only the shape is new.

### Default Dashboard Shell

- **Tell:** left sidebar, top bar, four stat cards, a chart, a table. Chosen before anyone asked what the screen is for, and identical whether it manages invoices, patients, or servers.
- **Why:** it is the landing-page template problem in an app: a layout picked from memory instead of from the work the screen supports. Swap the labels and it belongs to any product.
- **Fix:** name the screen's job and the one decision the user makes on it, then build the hierarchy around that (C-3, R-20). If the job is "spot the failing job and retry it", the failing jobs are the page and the stat row is a footnote. Sections that survive only because dashboards usually have them get cut (C-3).

### Scaffold Sidebar

- **Tell:** the page got a design pass and the navigation did not: one flat list of eight or more identical rows, "active" is only a slightly darker tint, no hover or pressed state, a collapse that clips labels mid-word, and on a phone the rail disappears with no trigger.
- **Why:** the shell is on every screen, so its defects are paid on every navigation. It is the most-seen element in the product and the only one nobody designed. Avoiding the stat-row template is not permission to leave the shell at its starter value.
- **Fix:** design the shell as a component. Group destinations with a quiet label, mark the current one with shape or weight as well as color, and keep that marker when the rail collapses to icons (R-24, R-25). Collapse is a real button with `aria-expanded`, every icon-only destination keeps an accessible name (R-39), and on a phone the control returns as a sheet with a trigger, Escape to close, and focus back on the trigger (R-26, C-4). Rows meet the touch target minimum (R-03), and destinations that load asynchronously arrive as skeleton rows instead of a jump (R-27).

### Stat Cards With Invented Numbers

- **Tell:** a row of four cards reading 12,483 / 94.2% / $48.2K / 1,204, each with a green "+12% this week" delta.
- **Why:** the numbers are decoration, and the deltas are worse: a trend claim with no series behind it. Real dashboards have metrics that matter and metrics that do not, so four equal cards is already a hierarchy failure.
- **Fix:** show real numbers or none (R-17, R-38). Wire the cards to real data, or ship the one metric that is real. A delta appears only when the comparison period is real and named. If the screen is a prototype, label the values as placeholder where the user can see it (R-38).

### Filler Activity Feed

- **Tell:** "Sarah Chen updated a document, 2 hours ago", repeated with rotating names and avatars.
- **Why:** invented people, invented events. It is the testimonial section wearing a different layout, and it makes an empty product look busy.
- **Fix:** the feed shows real events or does not ship (R-18, R-38). An honest empty state beats a fabricated feed, and it tells the user what to do first (R-27).

### Charts Without a Question

- **Tell:** a line or donut chart placed because the space looked bare, with a generic title ("Overview", "Performance") and no axis the reader can act on.
- **Why:** a chart is an answer. Without the question, it is texture, and it costs more attention than a sentence would.
- **Fix:** write the question the chart answers before drawing it, and put that question in the title ("Failed jobs per hour, last 24h"). If a sentence answers it better, write the sentence (C-3). Chart segments still need 3:1 contrast against their neighbours (R-25).

### Generic Table Columns

- **Tell:** Name, Status, Date, Actions, whatever the rows actually are, with a three-dot menu on every row.
- **Why:** the columns come from the table component, not from the data. The user scans for the field that decides their next move and it is not there.
- **Fix:** pick columns from the decision the user makes in this table, and put the deciding field early. The row menu holds actions that exist; anything that does nothing comes out (R-26).

### Filler Data in Fields and Columns

- **Tell:** empty form fields and table columns filled with fake but plausible data: `John Doe`, `johndoe@example.com`, `"Let's build something"`, phone numbers and dates that belong to nobody.
- **Why:** fabricated content disguised as real. It reads fine in a mockup and falls apart the moment a real user looks: the name is not a customer, the email is not a lead, and the message is a tagline. It is the strongest tell that the screen was generated, not built.
- **Fix:** leave empty cells empty, or use placeholders that clearly say what goes there: `Your Name`, `email@example.com`, `Drop your message here...`, or `[REAL DATA]` when a value is expected (R-23, R-38). Real data goes in when it exists. Generic filler copy like "Let's build something" is buzzword slop and does not belong in a data column (R-16).

### Placeholder Empty and Loading States

- **Tell:** "No data available" with an illustration, a bare spinner, or a full-page skeleton that mimics a layout the real data never fills.
- **Why:** R-27 requires the states, and these technically have them. They still tell the user nothing: no cause, no next action, no idea whether this is normal.
- **Fix:** an empty state says why it is empty and gives the one action that fills it ("No jobs yet. Run a sync to see results here"). A loading state says what it is loading. An error state says what failed and what to do next (R-27). First run, filtered to nothing, and permission denied are different screens and read differently.
