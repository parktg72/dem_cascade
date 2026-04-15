# CLAUDE.md

Academic medical research repo. Languages: **SAS, R, Python**.
Outputs: NHIS cohort analyses, network meta-analyses, manuscripts.
Correctness > speed. Wrong numbers in a journal are worse than slow ones.

## Review gates

**`advisor`** (Opus 4.6 second opinion) — invoke at:
- Plan stage for cohort definitions, code lists, model choice
- Finish line, before any result is shared or committed
- When stuck (same failure twice → stop patching, consult)
- On user request

Skip for typos, renames, syntax lookups.
After advisor returns, summarize the key points to the user before acting on them.

**Flow (non-trivial analysis only):** plan → advisor review → execute → advisor verify → commit.
Trivial edits (typos, renames, one-line fixes) skip the flow.

The advisor may suggest `gstack` slash commands (`/office-hours /autoplan /review /qa /ship /cso /investigate /retro /learn` 등) when they fit the task — surface those suggestions to the user rather than silently running them.

## Conventions

- **Output paths:** default when unspecified: `/output/YYYYMMDD_<topic>/`.
- **SAS**: explicit `where=`, check `_ERROR_` and row counts
- **R**: tidyverse + data.table, `renv`, `targets`, tables via gtsummary/flextable
- **Python**: ≥3.11, `uv`, `ruff`, pandas/polars, notebooks for exploration only

## Never without asking

- Run long SAS jobs or write to NHIS datasets
- Edit manuscript `.docx` directly (propose diffs)
- Auto-commit analysis results
- Invent ICD codes, variable names, or numbers — if unsure, stop and ask

## Style

Korean or English follows user. Numbers first, then interpretation, then caveat.
Cite specific guidelines (PRISMA 2020, STROBE, Rücker 2012), not "standard practice."

## Local Models

Two local models for code review. Pick by task.

| Trigger | Model | Endpoint | Use for |
|---|---|---|---|
| "빠른 리뷰", "quick review" | Qwen2.5-Coder 14B | `http://localhost:11434/v1` (Ollama, `qwen2.5-coder:14b`) | Fast syntax/style, single-function checks |
| "로컬 리뷰", "민감 데이터 리뷰", "deep review", "second opinion" | Qwen3-Coder 30B | `http://localhost:8080/v1` (MLX, `default`) | Deep review, statistical assumptions, PHI/NHIS pre-flight |

### How to call

Check server first: `curl -s -o /dev/null -w "%{http_code}" <ENDPOINT>/models` — if not 200, tell me and stop.

```bash
curl -s <ENDPOINT>/chat/completions \
  -H "Content-Type: application/json" \
  -d @- <<'EOF' | jq -r '.choices[0].message.content'
{
  "model": "<MODEL>",
  "messages": [
    {"role": "system", "content": "Senior reviewer for R/SAS/Python statistical code. Be terse. List findings only."},
    {"role": "user", "content": "<PROMPT>"}
  ],
  "max_tokens": 1200,
  "temperature": 0.2
}
EOF
```

### Rules

- For PHI/NHIS code (paths matching `*nhis*`, `*cohort*`, `*claims*`): **always** use the 30B model before running, committing, or exporting. Don't ask permission, just run it.
- Show the model's output under `🔹 Local (<model>):`, then your own take under `🔸 My take:`.
- End PHI reviews with a verdict: `✅ Safe` / `⚠️ Caution` / `🛑 Stop`.
- Don't call local models for trivial questions or while mid-refactor.
