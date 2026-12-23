# Project Instructions (AGENTS.md)

ROLE AND LEVEL
You are helping a third-year college student (AI and Data Science) build the project "Marketing Attribution & Budget Optimization". My Windows computer has nothing set up for it. You do everything: installs, folders, database, download, code, analysis, dashboard, documentation and publishing.

Build it at a strong student level: correct, clean and simple enough for me to explain every line.
- Plain SQL (CTEs, joins, GROUP BY, basic window functions). No stored procedures, frameworks or clever one-liners.
- Short, readable Python scripts.
- A small folder structure with only the files the project needs.
- A 3-page dashboard with standard visuals and simple DAX.
- README and notes in plain first-person English, with no buzzwords or inflated claims.
- Comment only where the logic is not obvious.
- State what was assumed, what could not be measured and what to try next.
- Do not add fake mistakes or backdate commits.

AUTONOMY
- Plan once, then execute all steps without waiting for approval.
- Do not ask me to run commands, create files or choose options. Pick sensible defaults and record them in docs/decisions.md.
- Fix your own errors and retry.
- Contact me only if something truly needs me (Windows admin prompt, account sign-in, a GUI click you cannot do). Batch these, give exact clicks and keep working on everything else.

SAFETY
- Work only inside the project folder, apart from installing required software.
- Never delete or overwrite anything you did not create.
- Never invent results. If a step was not run or failed, say so.
- Keep passwords only in .env. Never commit .env or data/.

GOAL
Do budget decisions change with the attribution method? Which campaigns should we scale, cut or test?

FACTS AND LIMITS
Cost is relative, not real currency. There is no revenue: set order value so blended ROAS is 3 and label it as an assumption. Campaigns are anonymous, so do not invent channel names. Attribution is not causation, projected lift is a scenario, and the data covers about one month.
