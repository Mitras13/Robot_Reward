"""Generic, dependency-free example for sending a Darkoob text message."""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send a text message with a Darkoob robot token")
    parser.add_argument("--server", default=os.environ.get("DARKOOB_SERVER"))
    parser.add_argument("--recipient", default=os.environ.get("DARKOOB_RECIPIENT"))
    parser.add_argument(
        "--kind",
        choices=("user", "group"),
        default=os.environ.get("DARKOOB_RECIPIENT_KIND", "user"),
    )
    parser.add_argument("--message", default=os.environ.get("DARKOOB_MESSAGE"))
    return parser.parse_args()


def build_payload(kind: str, recipient: str, message: str) -> dict[str, str]:
    payload = {"body": message}
    if kind == "group":
        payload["entity"] = recipient
    else:
        # `to` is the current field name; `user` keeps compatibility with
        # Darkoob installations that use the older field name.
        payload["to"] = recipient
        payload["user"] = recipient
    return payload


def send_message(server: str, token: str, payload: dict[str, str]) -> tuple[int, str]:
    request = Request(
        f"{server.rstrip('/')}/SendMessage",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        },
    )

    with urlopen(request, timeout=30) as response:
        return response.status, response.read().decode("utf-8").strip()


def main() -> int:
    args = parse_args()
    missing = [name for name in ("server", "recipient") if not getattr(args, name)]
    if missing:
        print(f"Missing option(s): {', '.join('--' + name for name in missing)}", file=sys.stderr)
        return 2

    token = os.environ.get("DARKOOB_BOT_TOKEN") or getpass.getpass("Robot token: ")
    message = args.message or input("Message: ").strip()
    if not token.strip() or not message.strip():
        print("Token and message are required.", file=sys.stderr)
        return 2

    payload = build_payload(args.kind, args.recipient.strip(), message.strip())

    try:
        status, response_body = send_message(args.server.strip(), token.strip(), payload)
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace").strip()
        print(f"HTTP {exc.code}: {details or exc.reason}", file=sys.stderr)
        return 1
    except (URLError, TimeoutError, OSError) as exc:
        print(f"Connection failed: {exc}", file=sys.stderr)
        return 1

    if not response_body or response_body == "OK":
        print(json.dumps({"accepted": True, "httpStatus": status}, indent=2))
        return 0

    try:
        response_data = json.loads(response_body)
    except json.JSONDecodeError:
        print(response_body)
        return 0

    print(json.dumps(response_data, ensure_ascii=False, indent=2))
    results = response_data.get("results", []) if isinstance(response_data, dict) else []
    return 1 if results and any(item.get("status") != "sent" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
