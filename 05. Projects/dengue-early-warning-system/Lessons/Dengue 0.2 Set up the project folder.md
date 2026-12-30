---
lesson: "0.2"
stage: 0
status: done
date: 2026-12-30
tags: [dengue-rebuild]
---

## In one sentence
The project now has its own Python, a list of files Git must skip, a first commit, and a private copy on GitHub.

## The idea
Like a new kitchen: my own tools (`.venv`), things that never leave the kitchen (`.gitignore`), and a photo album of each finished stage (Git). Data and models stay out of Git, because the code can make them again.

## Code
`.gitignore`
```gitignore
# Private: never share
.env

# Made by tools: can be made again
.venv/
__pycache__/
.pytest_cache/

# Data and models: too big, and our code can make them again
data/
models/
logs/

# My editor settings
.vscode/
```

## Line by line
| Line | What it does | Why we need it |
|---|---|---|
| `# ...` | A comment | Explains the group below it |
| `.env` | Skips the password file | A password on GitHub counts as stolen |
| `.venv/` | Skips the private Python folder | Thousands of files, and one command makes it again |
| `__pycache__/`, `.pytest_cache/` | Skip folders made by tools | They are not my work |
| `data/`, `models/`, `logs/` | Skip big or changing files | My code can make them again |
| `.vscode/` | Skips editor settings | Only for my computer |

## Run and test
- Python 3.13.2 in `.venv`. First commit `9e2370f`, pushed to `dengue-rebuild`.
- `git check-ignore -v .env .venv data/weekly.csv` shows lines 2, 5 and 10. Correct.

## My mistakes
- My `.gitignore` started with two lines made by the venv tool. One was `*`, which means "skip everything", so Git said "nothing to commit". I deleted both lines.

## Viva questions
- **What does a virtual environment solve?** Two projects can need different versions of one package. Each gets its own.
- **Why is the data not in Git?** It is big, and the scripts can download or rebuild it.
- **Git and GitHub, what is the difference?** Git saves snapshots on my computer. GitHub keeps an online copy.
- **Why must `.env` never be committed?** Git history keeps it, even after I delete the file.

## Links
- Before: [[Dengue 0.1 The whole system]]
- Next: [[Dengue 0.3 The dengue problem]]
- [[Dengue Rebuild - Home]]
- Related: [[00.02 Python Virtual Environments]], [[00.01 Git Branching and Commit Messages]], [[0.3 Git and GitHub]]

## My own words

