# Meeting Prep Assistant

An AI-assisted tool that turns client notes into a one-page meeting brief for a financial advisor, and lets staff search internal firm policies in plain English.

All client and policy data in this repo is **synthetic**. The tool is built around the controls a financial services firm needs: briefs are drafts that need human review, every number is checked against the source files, and the tool keeps working when the AI service is down.

## The Problem

Before a client review, an advisor reads through notes, account balances, open items, and firm checklists to build an agenda. It is manual, repetitive, and easy to miss a step, like an unreviewed beneficiary form or a policy that applies to a withdrawal request.

## What It Does

| Feature | Description |
|---|---|
| **Meeting brief** | Summarizes a client file into a snapshot, goals, open items, a suggested agenda, and questions to ask |
| **Policy search** | Finds the firm policies that apply by meaning, using LangChain and Gemini embeddings, with keyword search as a backup |
| **Fact check** | Flags any dollar amount, date, or number in the brief that does not appear in the source files |
| **Human review** | Every brief is labeled as a draft that needs advisor review |
| **Offline fallback** | If the AI is unavailable, builds the brief by copying from the source files only |
| **Evaluation** | Scores briefs for completeness, accuracy, and policy retrieval |

## How It Works

```mermaid
flowchart LR
    A[Client notes .md] --> B[Loader]
    K[Firm policies .md] --> S[Policy search<br/>LangChain embeddings,<br/>keyword backup]
    B --> S
    S --> P[Prompt builder]
    B --> P
    P --> G{Gemini available?}
    G -- yes --> L[Gemini draft]
    G -- no / error --> X[Extractive draft<br/>copied from source]
    L --> F[Fact check]
    X --> F
    F --> R[Brief marked DRAFT<br/>+ verification section]
    R --> H[Advisor review]
```

1. **Load:** parses the client file and policy files into sections.
2. **Search:** uses the client's open items and recent activity to find the most relevant policy sections by meaning, using Gemini embeddings in a LangChain vector store. If Gemini is unavailable, it switches to keyword search (TF-IDF), which runs locally.
3. **Generate:** sends the client notes and matching policies to Gemini through a LangChain chain with strict rules: use only the provided data, copy figures exactly, cite sections, no investment advice.
4. **Verify:** extracts every figure from the brief and checks it against the sources. Anything not found is listed as a warning.
5. **Review:** the brief is saved to `briefs/` with a draft banner and a verification section for the advisor.

## Quick Start (Windows PowerShell)

```powershell
git clone https://github.com/towsifpolok/meeting-prep-assistant.git
cd meeting-prep-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Optional: add a Gemini API key for AI mode
Copy-Item .env.example .env
notepad .env
```

No API key? Everything still runs in offline mode.

## Usage

```powershell
python -m prep_assistant list                                  # list client files
python -m prep_assistant search "withdrawal for a medical bill" # search firm policies by meaning
python -m prep_assistant search "medical bill" --offline         # keyword search only
python -m prep_assistant brief C-1003                          # one brief (AI mode)
python -m prep_assistant brief --all --offline                 # all briefs, no AI
```

See a sample: [docs/sample-brief.md](docs/sample-brief.md)

## Testing and Evaluation

```powershell
python -m pytest                 # 24 unit tests, no API key needed
python eval/run_eval.py          # score offline briefs
python eval/run_eval.py --live   # score Gemini briefs
python eval/compare_search.py    # keyword search vs. semantic search
```

Unit tests cover file parsing, bad input, policy search, the fact checker, fallback behavior, and a simulated AI that invents a figure (which the fact checker must catch).

The evaluation checks three things per client and writes a results table to `eval/`:

| Check | Question it answers |
|---|---|
| Required facts | Did the brief include the key items an advisor needs? |
| Fact check | Did any figure appear that is not in the source files? |
| Policy retrieval | Did search pull in the policy that applies? |

Current offline result: **3/3 cases pass**. See [eval/results_offline.md](eval/results_offline.md).

### Keyword search vs. semantic search

I tested both searches on the same 20 questions: 6 that use the policy's own words, 9 that are reworded, and 5 the policies don't cover. A separate set of 12 practice questions chose the score cutoffs, so nothing was tuned on the test questions.

<!-- search-results:start -->
| Search | Cutoff | Policy words | Reworded | Not covered | Right policy first | Total correct |
|---|---|---|---|---|---|---|
| Keyword, original cutoff | 0.05 | 6/6 | 1/9 | 2/5 | 7/15 | 9/20 |
| Keyword, tuned cutoff | 0.214 | 5/6 | 0/9 | 4/5 | 5/15 | 9/20 |
| Semantic, tuned cutoff | 0.621 | 6/6 | 6/9 | 5/5 | 10/15 | 17/20 |
<!-- search-results:end -->

Every question and result, including the misses, is in [eval/results_search.md](eval/results_search.md).

**What it missed:** three reworded questions scored below the cutoff, so the search returned nothing and sent the user to the Director of Operations. The most serious was a question about a private information leak, which should have found the same-day reporting rule. I left the cutoff alone, because changing it after seeing the results would be tuning on the test.

## Error Handling and Manual Fallback

| Situation | What happens |
|---|---|
| No API key, or `--offline` | Builds the brief from source text only |
| Semantic search fails or hits a limit | Switches to keyword search and records it in the brief (`Policy search: keyword`) |
| Gemini error, timeout, or empty reply | Retries with backoff, then falls back to offline mode (`mode: offline-fallback`) |
| AI includes a figure not in the sources | Brief is still saved, with a **WARNING** listing the figure; command exits with code 1 |
| Client file missing or badly formatted | That client is skipped with a clear error; other clients still run |
| No relevant policy found | Search says so and points the user to the Director of Operations |

**Manual fallback:** if the tool cannot run at all, advisors use `annual_review_checklist.md` and the client file directly. The brief is a time saver, not a required step.

## Security and Responsible AI

- Uses **synthetic data only**. Real client data would require approval and an approved AI provider.
- Client notes are passed to the model inside tags and labeled as data, not instructions, to reduce prompt injection risk.
- The model is told not to give investment, tax, or legal advice.
- API keys are read from `.env`, which is excluded from Git.
- Every brief requires advisor review before it is shared or saved.

## What I Learned From Testing

Live testing with Gemini (gemini-3.5-flash-lite) exposed problems the offline tests could not:

| Problem found | Cause | Fix |
|---|---|---|
| Brief dropped client concerns (401(k) rollover, market worry) | Prompt did not require every open item | Required all Open Items and Recent Activity |
| Every citation said [Accounts] | Section names were not reaching the model | Tagged every source line with its section name |
| Missed daughter's meeting permission | Policy search skipped Last Meeting Notes | Search now reads that section; returns 5 policies |
| Snapshot and balances dropped after a prompt change | Prompt did not say where they belong | Spelled out each section; added matching evaluation checks |

Each fix was paired with a new evaluation check, so the same problem can't return unnoticed.

## Limitations

- The fact check covers figures and dates, not wording. A sentence can still be misleading, which is why human review is required.
- Citation accuracy is not checked automatically; advisor review covers it.
- AI output varies between runs, so every required section is spelled out in the prompt and checked by the evaluation.
- The search comparison uses 20 questions and 9 policy sections, so it shows a direction, not proof. A real firm would need a larger test.
- Offline mode uses keyword search, which can miss a question that uses different words than the policy.
- Client files must follow the section format shown in `data/clients/`.

## Project Structure

```
prep_assistant/    app code: loader, keyword and semantic search, llm, brief, CLI
data/clients/      synthetic client notes
data/knowledge_base/  synthetic firm policies
tests/             unit tests
eval/              evaluation cases, script, and results
docs/              data mapping, user guide, sample brief
```

## More Docs

- [Data mapping](docs/data-mapping.md): which source fields feed each part of the brief
- [User guide](docs/user-guide.md): one-page guide for advisors

## Tech Stack

Python, LangChain, Google Gemini API (chat and embeddings), scikit-learn (TF-IDF), pytest
