# User Guide: Meeting Prep Assistant

A one-page guide for advisors and operations staff.

## What It Is For

Creates a draft brief before a client meeting: who the client is, their goals, open items, a suggested agenda, and the firm policies that apply.

## Create a Brief

1. Open PowerShell in the project folder and run `.\.venv\Scripts\Activate.ps1`.
2. Run `python -m prep_assistant brief C-1001` (replace with the client ID).
3. Open the brief in the `briefs` folder.

## Before You Use a Brief

- **Read the Verification section at the bottom.** If it shows a WARNING, check those figures against the client file and correct them.
- **Check the brief against the client file.** The brief is a draft, not a final document.
- **Never send a brief to a client.** It is for internal prep only.

## Search a Policy

Run `python -m prep_assistant search "your question"`, for example:

```
python -m prep_assistant search "family member at meeting"
```

If no result is found, ask the Director of Operations.

## If Something Goes Wrong

| You see | Do this |
|---|---|
| `mode: offline-fallback` | The AI was unavailable. The brief was copied from the file and is still usable. |
| `REVIEW: unsupported figures` | Correct the listed figures before using the brief. |
| `SKIPPED - File not found` | Check the client ID spelling. |
| The tool will not run | Prepare manually using the annual review checklist. Report the issue to operations. |

## Report a Problem

Report any wrong output, unexpected behavior, or possible data exposure to the Director of Operations the same day.
