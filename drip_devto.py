#!/usr/bin/env python3
"""Safe 3-Day Cadence Auto-Publisher for Staged DEV.to Drafts (Idempotent)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import ssl
import urllib.request

SCHEDULE = (
    ("2026-12-07", "Why 1:1 Token Pricing Lies for RAG & Agents:"),
    ("2026-12-10", "The Hidden Math of Zero-Egress S3 Storage:"),
)


def _req(key: str, method: str, path: str, body: dict | None = None) -> object:
    data = json.dumps(body).encode("utf-8") if body else None
    r = urllib.request.Request(
        f"https://dev.to/api{path}",
        data=data,
        method=method,
        headers={
            "api-key": key,
            "Accept": "application/vnd.forem.api-v1+json",
            "Content-Type": "application/json",
            "User-Agent": "OpenFinOpsDripScheduler/1.0",
        },
    )
    with urllib.request.urlopen(r, timeout=20, context=ssl.create_default_context()) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    key = os.environ.get("DEVTO_API_KEY", "").strip()
    if not key:
        print("DEVTO_API_KEY not configured; skipping.")
        return
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    unpublished = list(_req(key, "GET", "/articles/me/unpublished?per_page=30") or [])  # type: ignore[arg-type]
    for unlock_date, prefix in SCHEDULE:
        if today < unlock_date:
            print(f"[Pending {unlock_date}] {prefix}...")
            continue
        target = next((a for a in unpublished if str(a.get("title") or "").startswith(prefix)), None)
        if not target:
            print(f"[Already Published] {prefix}...")
            continue
        aid = target["id"]
        res = _req(key, "PUT", f"/articles/{aid}", {"article": {"published": True}})
        print(f"[Published Live on {today}] {res.get('url')}")  # type: ignore[union-attr]
        break


if __name__ == "__main__":
    main()
