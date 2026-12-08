#!/usr/bin/env python3
"""Standalone, zero-dependency cryptographic & privacy verifier for the
LojikVantage public audit ledger (`docstar1/lojik-public-audit-ledger`).

Extracted from the inline verifier executed by
`public_audit_ledger/.github/workflows/pulse.yml`, repackaged as a standalone
script that lives at the root of the public ledger tree so it can be pushed
with a standard `repo` OAuth scope (no `workflow` scope required).

Read-only by default: re-hashes every published CSV against
`predictions/manifest.json`, runs the public mask gate over every OPEN row,
confirms no private artefact is present in the tree, and cross-checks the
scorecard against the manifest. It never stamps or modifies `manifest.json`
(cloud stamping remains the job of the scheduled pulse workflow).

Usage::

    python verify_ledger_integrity.py                   # read-only, cwd = ledger root
    python verify_ledger_integrity.py --root <path>     # read-only, explicit tree
    python verify_ledger_integrity.py --read-only       # explicit read-only (default)

Exit code 0 + a ``[PASS]`` line on success; exit code 1 on any failure.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import io
import json
import re
import sys
from pathlib import Path


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


MASK_RE = re.compile(r"^\[LOCKED UNTIL WIN [\u2014-] ID LJK-\d{4}-\d{2}-[MS]\d{2}\]$")
FORBIDDEN_CONTENT = (
    r"\d+\.\d{2,}",   # decimal score
    r"%",             # percent
    r"\$",            # dollar
    r"\brank\b",      # rank
    r"\bscore\b",     # score
    r"\bsector\b",    # sector
)
FORBIDDEN_PATH_MARKERS = (
    "_PRIVATE_FULL.csv",
    "_salt_registry.json",
    ".db",
    ".env",
    "monthly_csv_private",
    "id_rsa",
)


def run(root: Path) -> int:
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    failures: list[dict] = []

    def check(ok: bool, name: str, detail: str) -> None:
        if not ok:
            failures.append({"ok": ok, "check": name, "detail": detail})
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    print(f"[verify_ledger_integrity] root={root}  time={now} UTC  mode=read-only")

    # ---- 1. manifest must exist -------------------------------------
    manifest_path = root / "predictions" / "manifest.json"
    if not manifest_path.exists():
        check(False, "manifest present", "predictions/manifest.json missing")
        print("\n[FAIL] Ledger integrity verification failed: manifest missing.")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    months = manifest.get("months") or []
    check(len(months) > 0, "manifest has months", f"{len(months)} cohort entries")

    # ---- 2. verify every cohort entry against actual CSV files ------
    for item in months:
        month = item.get("month", "?")
        for key, hash_key, bytes_key in (
            ("file", "sha256", "bytes"),
            ("ledger_file", "ledger_sha256", "ledger_bytes"),
        ):
            relative = str(item.get(key) or "")
            if not relative:
                check(False, f"{month} {key}", "no path in manifest entry")
                continue
            target = root / relative
            if not target.exists():
                check(False, f"{month} {key}", f"missing file: {relative}")
                continue
            raw = target.read_bytes()
            ok_sha = sha256_bytes(raw) == str(item.get(hash_key) or "")
            ok_bytes = len(raw) == int(item.get(bytes_key) or 0)
            ok_lf = b"\r\n" not in raw
            check(ok_sha, f"{month} sha256 {relative}", f"{len(raw)} bytes")
            check(ok_bytes, f"{month} bytes {relative}", f"{len(raw)} == {item.get(bytes_key)}")
            check(ok_lf, f"{month} LF endings {relative}", "no CRLF")

            # Mask gate: every OPEN row masked; no raw scores/ranks/%/$
            try:
                text = raw.decode("utf-8")
                rows = list(csv.DictReader(io.StringIO(text)))
                check(len(rows) > 0, f"{month} {key} non-empty", f"{len(rows)} rows")
                masked = 0
                leaked = []
                for row in rows:
                    entity = (row.get("entity_display_name") or "").strip()
                    status = row.get("evaluation_status") or ""
                    if status.startswith("OPEN"):
                        if MASK_RE.match(entity):
                            masked += 1
                        else:
                            leaked.append(f"unmasked OPEN entity: {entity[:80]}")
                    for col in ("entity_display_name", "evaluation_status", "asset_class", "conviction_band"):
                        val = row.get(col) or ""
                        for pat in FORBIDDEN_CONTENT:
                            if re.search(pat, val, flags=re.IGNORECASE):
                                leaked.append(f"{col} leaks '{pat}': {val[:80]}")
                check(not leaked, f"{month} {key} mask gate",
                      f"{masked} OPEN rows masked" + (f"; leaks: {leaked[:3]}" if leaked else ""))
            except Exception as exc:
                check(False, f"{month} {key} mask gate", f"parse error: {exc}")

    # ---- 3. zero private files anywhere in the repo -----------------
    leaked_paths = []
    for path in root.rglob("*"):
        if path.is_file() and ".git" not in path.parts:
            lowered = path.as_posix().lower()
            if any(m.lower() in lowered for m in FORBIDDEN_PATH_MARKERS):
                leaked_paths.append(path.as_posix())
    check(not leaked_paths, "no private files",
          str(leaked_paths[:5]) if leaked_paths else "none present")

    # ---- 4. scorecard consistency with manifest ---------------------
    scorecard_path = root / "scorecard" / "monthly_scorecard_summary.csv"
    scorecard_exists = scorecard_path.exists()
    check(scorecard_exists, "scorecard present",
          "scorecard/monthly_scorecard_summary.csv" if scorecard_exists else "missing")
    if scorecard_exists:
        try:
            score_raw = scorecard_path.read_bytes()
            check(b"\r" not in score_raw, "scorecard LF only", "no CR bytes")
            score_rows = list(csv.DictReader(io.StringIO(score_raw.decode("utf-8"))))
            manifest_months = {m["month"] for m in months}
            scorecard_months = {r.get("evaluation_period") for r in score_rows if r.get("evaluation_period")}
            overlap = manifest_months & scorecard_months
            check(len(overlap) > 0, "scorecard overlaps manifest months", f"{len(overlap)} shared months")
            for r in score_rows:
                period = r.get("evaluation_period") or ""
                if period in manifest_months:
                    check(r.get("our_misses") == "0", f"scorecard {period} misses", f"our_misses={r.get('our_misses')}")
                    check(r.get("open_tracking") == "75", f"scorecard {period} open", f"open_tracking={r.get('open_tracking')}")
                    check(r.get("confirmed_wins") == "0", f"scorecard {period} wins", f"confirmed_wins={r.get('confirmed_wins')}")
        except Exception as exc:
            check(False, "scorecard parse", str(exc))

    # ---- 5. result --------------------------------------------------
    if failures:
        print(f"\n[FAIL] Ledger integrity verification failed: {len(failures)} check(s)")
        for f in failures:
            print(f"  FAIL: {f['check']} — {f['detail']}")
        return 1

    print(f"\n[PASS] Ledger integrity verified — all checks passed (read-only, {now} UTC).")
    print(f"[PASS] {len(months)} cohort(s) hashed & mask-gated; no private artefacts; scorecard consistent.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Standalone ledger integrity verifier")
    parser.add_argument("--root", default=".", help="ledger root directory (default: current directory)")
    parser.add_argument("--read-only", action="store_true", help="read-only verification (default behaviour)")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[FAIL] ledger root not found: {root}")
        return 1
    return run(root)


if __name__ == "__main__":
    sys.exit(main())
