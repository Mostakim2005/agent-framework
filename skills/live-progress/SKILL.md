---
name: live-progress
description: >-
  Renders dual-consumer two-level ASCII progress bars (in-place ANSI on interactive TTY; throttled
  2-line [ALL]/[CUR] snapshots + optional atomic state-file in background task logs) via
  scripts/progress_tracker.py. Use for all multi-item or long-running terminal tasks (batch indexing,
  scans, migrations, media processing, builds) to show overall %, remaining items, sub-step chunks,
  and ETA without polluting agent context or stdout.
---

# Live Dual-Consumer ASCII Progress (`live-progress`)

Gives humans rich, weighted two-level progress (`ALL` overall % + remaining + ETA, and `CUR` item chunks + rate) while keeping background task logs and agent context lean.

## 1. Core Rules
1. **Keep `stdout` Machine-Clean:** Emit progress strictly to `stderr`; reserve `stdout` for final JSON or command output.
2. **Adapt to TTY vs. Log (`isatty()`):**
   - Interactive TTY: redraws the 2-line `[ALL]` / `[CUR]` dashboard in place with ANSI escapes (zero scroll spam).
   - Background task / pipe (`not isatty()`): throttles updates to ~20s intervals or 25% item boundaries so logs stay compact and `manage_task(status)` always shows a fresh 2-line snapshot at the tail.
3. **Use Atomic Snapshot File When Needed (`--state-file`):** Write a tiny overwritten JSON snapshot (~150 bytes) so status checks read 1 short record instead of scanning long logs.

## 2. Python Batch Loop Usage (`BatchProgress`)
```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".agent-templates/skills/live-progress/scripts"))
from progress_tracker import BatchProgress

tracker = BatchProgress(
    [(p.name, max(1, p.stat().st_size)) for p in files],  # weight by file size for accurate overall % & ETA
    item_name="books",
    unit_name="chunks",
    state_file=Path("progress_state.json"),
)
for i, path in enumerate(files):
    tracker.start_item(i, label=path.stem, total_units=0)
    # inside chunk callback:
    # tracker.update_item(done, total, detail=modality)
    tracker.finish_item(status="indexed", summary=f"chunks={total}")
tracker.finish()
```

## 3. CLI Pipe Usage (Shell Loops / Line-Emitting Tools)
```powershell
<line-emitting-command> | python "%USERPROFILE%\.agent-templates\skills\live-progress\scripts\progress_tracker.py" --total 120 --label "Verify Files" --unit files
```
*(In other skill roots, resolve `scripts/progress_tracker.py` relative to this `SKILL.md`.)*
