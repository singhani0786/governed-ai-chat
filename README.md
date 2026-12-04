# Governed AI Chat project pack

Start with HANDBOOK.md sections 1-4 and tickets/T01.md. The companion PDF is the reading edition.

- `tickets/T01.md` through `T56.md`: complete issue bodies, dependencies, acceptance and learning checks.
- `backlog.csv`: tracking index. CSV is not a native GitHub issue-import format.
- `schedule.csv`: eight-week effort allocation at 22 hours per week.
- `checklists/UAT.csv`: 26 final acceptance scenarios, initially Not run.
- `checklists/RAG_evaluation.csv`: ten questions with expected facts and owner isolation.
- `sample_documents/`: invented fixtures. Upload learning-policy.md, release-playbook.md and unrelated-garden.md as A; upload owner-b-secret.md as B. Keep malicious-evidence.md for separate adversarial tests so it does not contaminate the baseline evaluation corpus.
- `templates/`: reflection and pull-request templates.
- `diagrams/`: architecture diagrams and per-ticket scope maps; dark boxes mark affected areas.

This pack is a specification and learning backlog, not application source. Nothing has been deployed or created in your GitHub account.

To create an issue, copy one ticket Markdown body into GitHub, or explicitly run a command such as:

```sh
gh issue create --repo OWNER/governed-ai-chat --title "T01: Create the repository and first PR" --body-file tickets/T01.md
```

Run such commands only after configuring your own repository and reviewing the body. Relative scope-map image paths require the diagrams to be committed and the issue image URLs adjusted to repository raw/file URLs; alternatively use the text scope listed in backlog.csv.

All estimates include the short lab, checks and reflection. They are time boxes. Use the weekly buffer for unfamiliar integration work; do not bypass identity or isolation to meet a date.
