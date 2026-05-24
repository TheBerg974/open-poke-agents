"""
executor.py — Gmail Draft sub-agent executor.

Expected tool_input keys:
    to      (str)  — recipient email address
    subject (str)  — email subject
    body    (str)  — email body (plain text or HTML)
    send    (bool) — True to send immediately, False to save as draft (default)

Returns a dict with:
    status  — "draft_saved" | "sent" | "error"
    id      — Gmail draft/message ID
    message — human-readable summary
"""

from __future__ import annotations

import os
from typing import Any


async def execute(tool_input: dict[str, Any]) -> dict[str, Any]:
    to: str = tool_input["to"]
    subject: str = tool_input["subject"]
    body: str = tool_input["body"]
    send: bool = tool_input.get("send", False)

    # ------------------------------------------------------------------ #
    # Replace the stub below with real Gmail API calls once credentials   #
    # are configured (set GMAIL_CREDENTIALS_PATH env var).                #
    # ------------------------------------------------------------------ #
    credentials_path = os.getenv("GMAIL_CREDENTIALS_PATH")

    if not credentials_path:
        # Stub / dev mode — return a simulated success response.
        action = "sent" if send else "draft_saved"
        return {
            "status": action,
            "id": "stub-id-12345",
            "message": f"[STUB] Email to {to} {'sent' if send else 'saved as draft'} successfully.",
        }

    # Production path — wire in google-auth + googleapiclient here.
    raise NotImplementedError(
        "Gmail API integration not yet implemented. "
        "Set GMAIL_CREDENTIALS_PATH and add google-auth dependencies."
    )
