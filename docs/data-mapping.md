# Data Mapping

How each source field flows into the meeting brief.

## Client File Format

Each client is one markdown file in `data/clients/`, named by client ID (`C-1001.md`). Sections start with `## ` and each fact is a bullet.

| Source section | Required | Example | Used in brief section |
|---|---|---|---|
| Profile | Yes | `Next meeting: 2027-03-12, annual review` | Snapshot; also used as a policy search query |
| Goals | Yes | `Retire when Marcus turns 64` | Goals and Progress |
| Accounts | Yes | `Joint brokerage: $412,000` | Goals and Progress |
| Recent Activity | No | `2026-12-01: Dana uploaded updated beneficiary forms` | Open Items; also used as a policy search query |
| Open Items | Yes | `Review updated beneficiary forms` | Open Items, Suggested Agenda; also used as a policy search query |
| Last Meeting Notes (date) | No | `Clients felt comfortable with current allocation.` | Last Meeting / Questions to Ask |

Missing sections show as `Not in file` rather than causing an error. A file with no `## ` sections is rejected.

## Policy File Format

Each policy is a markdown file in `data/knowledge_base/`. Every `## ` section becomes one searchable chunk, cited as `file.md#Section`.

## Brief Output

| Brief section | Source | AI mode | Offline mode |
|---|---|---|---|
| Snapshot | Profile | Summarized | Copied |
| Goals and Progress | Goals, Accounts | Summarized | Copied |
| Open Items to Resolve | Open Items, Recent Activity | Summarized | Copied |
| Suggested Agenda | Open Items | Written by AI | One line per open item, plus goals review |
| Policy Reminders | Top 5 policy search results | Summarized | Copied |
| Questions to Ask | All sections | Written by AI | Not included |
| Verification | Fact check result | Always added | Always added |

## Dependencies

| Dependency | Needed for | If missing |
|---|---|---|
| Gemini API key | AI mode | Offline mode |
| `langchain-google-genai` package | AI mode | Offline mode |
| scikit-learn | Policy search | Tool will not start |
| Client and policy folders | Everything | Clear error message |
