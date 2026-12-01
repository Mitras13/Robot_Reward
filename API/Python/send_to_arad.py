"""Send one text message from a Darkoob robot."""

from __future__ import annotations

import getpass
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SERVER = "https://darkoob.yekaan.ir"
RECIPIENT = "azadeh"
TIMEOUT_SECONDS = 30


def send_message(token: str, message: str) -> dict:
    payload = json.dumps(
        {
            "body": message,
            # Current Pezhva versions read `to`; keep `user` for compatibility
            # with older Darkoob installations.
            "to": RECIPIENT,
            "user": RECIPIENT,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    request = Request(
        f"{SERVER.rstrip('/')}/SendMessage",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        },
    )

    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read().decode("utf-8").strip()
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace").strip()
        error = f"HTTP {exc.code}"
        if details:
            error = f"{error}: {details}"
        return _result("failed", [], error)
    except (URLError, TimeoutError, OSError) as exc:
        return _result("failed", [], str(exc))

    if not body or body == "OK":
        return _result("sent", [])

    try:
        response_data = json.loads(body)
        delivery = response_data["results"][0]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        return _result("failed", [], "Unexpected response from Darkoob")

    status = delivery.get("status", "failed")
    message_ids = delivery.get("messageIds", [])
    error = None if status == "sent" else f"Darkoob returned status: {status}"
    return _result(status, message_ids, error)


def _result(status: str, message_ids: list, error: str | None = None) -> dict:
    delivery = {"status": status, "message_ids": message_ids}
    if error:
        delivery["error"] = error

    item = {
        "recipient": RECIPIENT,
        "kind": "user",
        "status": status,
        "message_ids": message_ids,
        "deliveries": [delivery],
    }
    return {
        "successful": 1 if status == "sent" else 0,
        "failed": 0 if status == "sent" else 1,
        "results": [item],
    }


def main() -> int:
    token = os.environ.get("DARKOOB_BOT_TOKEN") or getpass.getpass(
        "Enter bot token"
    )
    message = input("Enter message").strip()

    if not token.strip():
        print("Token is invalid", file=sys.stderr)
        return 2
    if not message:
        print("Body can't be empty.", file=sys.stderr)
        return 2

    result = send_message(token.strip(), message)
    print(json.dumps(result, ensure_ascii=False, indent=2))

    return 0 if result["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
