"""
Persistent recent-activity log for JBMS.

Stores the last _MAX_ENTRIES activity events in core/activity_log.json.
Each entry is a plain dict — no Qt dependency so it can be imported anywhere.
"""

import json
import os
from datetime import datetime

_LOG_FILE = os.path.join(os.path.dirname(__file__), "activity_log.json")
_MAX_ENTRIES = 20

# ── Activity types (constants for consistent string keys) ─────────────────────
TYPE_SCRIPT     = "script"       # single bug-script execution
TYPE_REGRESSION = "regression"   # regression suite run
TYPE_BUG_RECORD = "bug_record"   # bug recorded + created in Jira

# ── Status constants ──────────────────────────────────────────────────────────
STATUS_PASSED  = "passed"
STATUS_FAILED  = "failed"
STATUS_CREATED = "created"


# ─────────────────────────────────────────────────────────────────────────────
def _load() -> list:
    try:
        with open(_LOG_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("activities", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(activities: list) -> None:
    os.makedirs(os.path.dirname(_LOG_FILE), exist_ok=True)
    with open(_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump({"activities": activities}, f, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
def add_activity(
    activity_type: str,
    status: str,
    project_key: str = "",
    issue_key: str = "",
    details: str = "",
    report_path: str = "",
) -> None:
    """Prepend a new activity entry and persist to disk."""
    entry = {
        "type":        activity_type,
        "status":      status,
        "project_key": project_key,
        "issue_key":   issue_key,
        "details":     details,
        "report_path": report_path,
        "timestamp":   datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    activities = _load()
    activities.insert(0, entry)
    _save(activities[:_MAX_ENTRIES])


def get_activities(limit: int = 5) -> list:
    """Return the most recent *limit* activity entries (newest first)."""
    return _load()[:limit]
