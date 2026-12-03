"""Zero-dependency two-level ASCII progress tracker for humans (TTY) and agents (throttled logs).

Supports both Python import (`BatchProgress`) and CLI stdin-line wrapper mode:
    <producer> | python progress_tracker.py --total 100 --label "Scan" --unit files
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO


def fmt_duration(seconds: float | None) -> str:
    """Format seconds as compact human duration (e.g. 42s, 11m20s, 1h05m)."""
    if seconds is None or seconds < 0:
        return "--"
    sec = int(round(seconds))
    if sec < 60:
        return f"{sec}s"
    mins, rem_s = divmod(sec, 60)
    if mins < 60:
        return f"{mins}m{rem_s:02d}s"
    hrs, rem_m = divmod(mins, 60)
    return f"{hrs}h{rem_m:02d}m"


def ascii_bar(fraction: float, width: int = 20) -> str:
    """Render an ASCII progress bar like [##########----------]."""
    clamped = max(0.0, min(1.0, fraction))
    filled = int(round(width * clamped))
    return f"[{'#' * filled}{'-' * (width - filled)}]"


class BatchProgress:
    """Two-level weighted progress bar: in-place ANSI on TTY, throttled snapshots in logs."""

    def __init__(
        self,
        items: Sequence[tuple[str, float]] | int,
        *,
        item_name: str = "items",
        unit_name: str = "units",
        stream: TextIO | None = None,
        state_file: Path | str | None = None,
        throttle_seconds: float | None = None,
        bar_width: int = 20,
    ) -> None:
        if isinstance(items, int):
            self._items = [(f"Item {i + 1}", 1.0) for i in range(max(1, items))]
        else:
            self._items = [(str(lbl), max(1.0, float(w))) for lbl, w in items] or [("Task", 1.0)]

        self.total_items = len(self._items)
        self.total_weight = sum(w for _, w in self._items)
        self.item_name = item_name
        self.unit_name = unit_name
        self.stream = stream or sys.stderr
        self.is_tty = bool(getattr(self.stream, "isatty", lambda: False)())
        self.throttle_seconds = (
            throttle_seconds if throttle_seconds is not None else (0.2 if self.is_tty else 20.0)
        )
        self.bar_width = bar_width
        self.state_file = Path(state_file) if state_file else None

        self._started_at = time.monotonic()
        self._last_emit = 0.0
        self._last_bucket = -1
        self._tty_drawn = False

        self._completed_items = 0
        self._completed_weight = 0.0
        self._current_idx = -1
        self._current_label = ""
        self._current_weight = 1.0
        self._current_done = 0
        self._current_total = 0
        self._current_started = self._started_at
        self._current_detail = ""
        self._total_units_done = 0

    def _overall_fraction(self) -> float:
        cur_frac = (
            min(1.0, self._current_done / self._current_total)
            if self._current_total > 0 and self._current_idx >= 0
            else 0.0
        )
        done_w = self._completed_weight + (
            self._current_weight * cur_frac if self._current_idx >= 0 else 0.0
        )
        return max(0.0, min(1.0, done_w / self.total_weight))

    def _write_state(self, overall_frac: float, cur_frac: float, eta_s: float | None) -> None:
        if self.state_file is None:
            return
        payload = {
            "overall_pct": round(overall_frac * 100, 1),
            "items_done": self._completed_items,
            "items_total": self.total_items,
            "items_remaining": max(0, self.total_items - self._completed_items),
            "current_index": self._current_idx + 1 if self._current_idx >= 0 else 0,
            "current_item": self._current_label,
            "current_done": self._current_done,
            "current_total": self._current_total,
            "current_pct": round(cur_frac * 100, 1),
            "elapsed_s": round(time.monotonic() - self._started_at, 1),
            "eta_s": round(eta_s, 1) if eta_s is not None else None,
        }
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_suffix(self.state_file.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.state_file)

    def _render(self, *, force: bool = False) -> None:
        now = time.monotonic()
        cur_frac = (self._current_done / self._current_total) if self._current_total > 0 else 0.0
        bucket = int(cur_frac * 4)  # 0%, 25%, 50%, 75%, 100%
        if not force:
            elapsed_emit = now - self._last_emit
            if elapsed_emit < self.throttle_seconds and bucket <= self._last_bucket:
                return

        overall_frac = self._overall_fraction()
        elapsed = now - self._started_at
        eta_s = (
            elapsed * (1.0 - overall_frac) / overall_frac
            if overall_frac >= 0.03 and overall_frac < 1.0
            else (0.0 if overall_frac >= 1.0 else None)
        )
        cur_elapsed = max(0.001, now - self._current_started)
        rate = self._current_done / cur_elapsed if self._current_done > 0 else 0.0
        cur_rem = max(0, self._current_total - self._current_done)
        items_rem = max(0, self.total_items - self._completed_items)

        all_line = (
            f"ALL {ascii_bar(overall_frac, self.bar_width)} {int(overall_frac * 100):3d}% | "
            f"{self.item_name}: {self._completed_items}/{self.total_items} ({items_rem} left) | "
            f"Elapsed {fmt_duration(elapsed)} | ETA {fmt_duration(eta_s)}"
        )
        idx_disp = max(1, self._current_idx + 1)
        detail = f" ({self._current_detail})" if self._current_detail else ""
        cur_line = (
            f"CUR {ascii_bar(cur_frac, self.bar_width)} {int(cur_frac * 100):3d}% | "
            f"{idx_disp}/{self.total_items}: {self._current_done}/{self._current_total} "
            f"{self.unit_name} ({cur_rem} left, {rate:.1f}/s){detail} | {self._current_label[:44]}"
        )

        if self.is_tty:
            if self._tty_drawn:
                self.stream.write(f"\x1b[2A\r\x1b[K{all_line}\n\r\x1b[K{cur_line}\n")
            else:
                self.stream.write(f"{all_line}\n{cur_line}\n")
                self._tty_drawn = True
        else:
            self.stream.write(f"{all_line}\n{cur_line}\n")
        self.stream.flush()

        self._write_state(overall_frac, cur_frac, eta_s)
        self._last_emit = now
        self._last_bucket = max(self._last_bucket, bucket)

    def start_item(self, index: int, *, label: str | None = None, total_units: int = 0) -> None:
        """Begin tracking item `index` (0-based)."""
        self._current_idx = index
        def_label, def_weight = self._items[index]
        self._current_label = label or def_label
        self._current_weight = def_weight
        self._current_done = 0
        self._current_total = max(0, int(total_units))
        self._current_started = time.monotonic()
        self._current_detail = ""
        self._last_bucket = -1
        self._render(force=True)

    def update_item(self, done_units: int, total_units: int | None = None, *, detail: str = "") -> None:
        """Update sub-step progress for the active item."""
        if total_units is not None and total_units > 0:
            self._current_total = int(total_units)
        self._current_done = max(0, int(done_units))
        if detail:
            self._current_detail = detail
        self._render(force=False)

    def finish_item(self, *, status: str = "ok", summary: str = "", units: int | None = None) -> None:
        """Mark the active item complete and emit a crisp 1-line milestone."""
        done_units = units if units is not None else max(self._current_done, self._current_total)
        self._total_units_done += done_units
        self._completed_items += 1
        self._completed_weight += self._current_weight
        cur_elapsed = time.monotonic() - self._current_started
        self._current_idx = -1

        overall_frac = self._overall_fraction()
        elapsed = time.monotonic() - self._started_at
        eta_s = (
            elapsed * (1.0 - overall_frac) / overall_frac
            if overall_frac >= 0.03 and overall_frac < 1.0
            else (0.0 if overall_frac >= 1.0 else None)
        )
        items_rem = max(0, self.total_items - self._completed_items)
        extra = f" | {summary}" if summary else ""
        msg = (
            f"DONE {ascii_bar(overall_frac, self.bar_width)} {int(overall_frac * 100):3d}% | "
            f"{self._completed_items}/{self.total_items} ({items_rem} left) | "
            f"[{status}] {self._current_label[:46]} ({fmt_duration(cur_elapsed)}{extra}, ETA {fmt_duration(eta_s)})"
        )
        if self.is_tty and self._tty_drawn:
            self.stream.write(f"\x1b[2A\r\x1b[K{msg}\n\r\x1b[K\n")
            self._tty_drawn = False
        else:
            self.stream.write(f"{msg}\n")
        self.stream.flush()
        self._write_state(overall_frac, 1.0, eta_s)

    def finish(self) -> None:
        """Emit final 100% completion line."""
        elapsed = time.monotonic() - self._started_at
        self._write_state(1.0, 1.0, 0.0)
        self.stream.write(
            f"COMPLETE {ascii_bar(1.0, self.bar_width)} 100% | "
            f"{self._completed_items}/{self.total_items} {self.item_name} | "
            f"{self._total_units_done} {self.unit_name} in {fmt_duration(elapsed)}\n"
        )
        self.stream.flush()


def main() -> None:
    """CLI pipe mode: count lines from stdin against --total and render live progress."""
    parser = argparse.ArgumentParser(description="Render live two-level ASCII progress from stdin.")
    parser.add_argument("--total", type=int, required=True, help="Expected total units.")
    parser.add_argument("--label", default="Task", help="Active task label.")
    parser.add_argument("--unit", default="items", help="Unit name (e.g. files, lines).")
    parser.add_argument("--state-file", default="", help="Optional atomic JSON snapshot path.")
    parser.add_argument("--echo", action="store_true", help="Forward stdin lines to stdout.")
    args = parser.parse_args()

    tracker = BatchProgress(
        [(args.label, 1.0)],
        item_name="tasks",
        unit_name=args.unit,
        state_file=args.state_file or None,
    )
    tracker.start_item(0, label=args.label, total_units=args.total)
    count = 0
    for line in sys.stdin:
        count += 1
        tracker.update_item(count, args.total)
        if args.echo:
            sys.stdout.write(line)
    tracker.finish_item(status="ok", summary=f"{count} {args.unit}")
    tracker.finish()


if __name__ == "__main__":
    main()
