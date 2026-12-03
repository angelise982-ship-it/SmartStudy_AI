
# approval.py
# COMP2319 Comprehensive Project
# SmartStudy AI - Human Approval System

import argparse
import hashlib
import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone

from configure import PENDING_DIR, REQUIRE_HUMAN_APPROVAL

DB_PATH = PENDING_DIR / "approvals.db"

RISKY_ACTIONS = {
    "send_email",
    "delete_note",
    "submit_assignment",
    "share_document",
}

# This project uses safe local simulations.
# No real email, submission, or sharing occurs.


def timestamp():
    return datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )


def connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def setup():
    PENDING_DIR.mkdir(parents=True, exist_ok=True)

    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS approvals (
                id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                arguments TEXT NOT NULL,
                reason TEXT NOT NULL,
                fingerprint TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                decided_at TEXT
            )
        """)

        con.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            one_active_request
            ON approvals(fingerprint)
            WHERE status IN ('pending', 'approved')
        """)


def fingerprint(action, arguments):
    data = json.dumps(
        {"action": action, "arguments": arguments},
        sort_keys=True
    )
    return hashlib.sha256(data.encode()).hexdigest()


def check_arguments(action, arguments):
    if action not in RISKY_ACTIONS:
        raise ValueError("Unknown risky action.")

    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be a dictionary.")

    # Only safe, simulated actions are supported.
    # Do not store passwords or personal information.
    serialized = json.dumps(arguments)

    if len(serialized) > 3000:
        raise ValueError("Arguments are too long.")

    if re.search(
        r"(?i)(password|api[_ -]?key|secret|token)",
        serialized
    ):
        raise ValueError(
            "Possible secret detected. Request refused."
        )


def request_approval(action, arguments, reason):
    """Create a pending request without executing it."""
    setup()
    check_arguments(action, arguments)

    if not REQUIRE_HUMAN_APPROVAL:
        raise RuntimeError(
            "Human approval must remain enabled."
        )

    digest = fingerprint(action, arguments)

    with connect() as con:
        existing = con.execute(
            """
            SELECT id, status FROM approvals
            WHERE fingerprint = ?
              AND status IN ('pending', 'approved')
            """,
            (digest,)
        ).fetchone()

        if existing:
            return {
                "id": existing["id"],
                "status": existing["status"],
                "message": "Request already exists."
            }

        request_id = uuid.uuid4().hex[:8]

        con.execute(
            """
            INSERT INTO approvals
            (id, action, arguments, reason,
             fingerprint, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                request_id,
                action,
                json.dumps(arguments),
                reason,
                digest,
                timestamp()
            )
        )

    return {
        "id": request_id,
        "status": "pending",
        "message": "Waiting for human approval."
    }


def list_pending():
    """Display requests awaiting a human decision."""
    setup()

    with connect() as con:
        rows = con.execute(
            """
            SELECT * FROM approvals
            WHERE status = 'pending'
            ORDER BY created_at
            """
        ).fetchall()

    if not rows:
        print("No pending requests.")
        return

    for row in rows:
        print("\n--------------------------")
        print("ID:", row["id"])
        print("Action:", row["action"])
        print("Arguments:", row["arguments"])
        print("Reason:", row["reason"])
        print("Status:", row["status"])


def decide(request_id, approve=False):
    """Approve or deny a request exactly once."""
    setup()

    with connect() as con:
        con.execute("BEGIN IMMEDIATE")

        row = con.execute(
            "SELECT * FROM approvals WHERE id = ?",
            (request_id,)
        ).fetchone()

        if row is None:
            return "Request not found."

        if row["status"] != "pending":
            return (
                "Request already decided. "
                "No second execution allowed."
            )

        new_status = "approved" if approve else "denied"

        con.execute(
            """
            UPDATE approvals
            SET status = ?, decided_at = ?
            WHERE id = ? AND status = 'pending'
            """,
            (new_status, timestamp(), request_id)
        )

    if not approve:
        return f"Request {request_id} denied."

    # Safe simulation only.
    # Real external actions would require a separate,
    # carefully controlled execution handler.
    return (
        f"Request {request_id} approved. "
        "Action recorded as a simulation; "
        "no external action was performed."
    )


def main():
    parser = argparse.ArgumentParser(
        description="SmartStudy AI approval system"
    )

    parser.add_argument(
        "command",
        choices=["demo", "list", "approve", "deny"]
    )

    parser.add_argument("--id")

    args = parser.parse_args()

    if args.command == "demo":
        result = request_approval(
            "send_email",
            {
                "recipient": "fictional-instructor",
                "message": "May I ask about the assignment?"
            },
            "Student requested an email draft to be sent."
        )
        print(json.dumps(result, indent=2))

    elif args.command == "list":
        list_pending()

    elif args.command in ("approve", "deny"):
        if not args.id:
            parser.error("--id is required")

        result = decide(
            args.id,
            approve=(args.command == "approve")
        )
        print(result)


if __name__ == "__main__":
    main()
