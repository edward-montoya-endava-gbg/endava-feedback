#!/usr/bin/env python3
"""Resolve the current manager-id from `git config user.email`.

Manager-id is derived deterministically from the local part of the email by:
  - lowercasing
  - replacing dots / underscores with hyphens
  - stripping trailing digits commonly used in corporate emails (rare but defensive)

Examples:
    sofia.gomez@endava.com    -> sofia-gomez
    DIEGO_RIVERA@endava.com   -> diego-rivera
    edward.montoya@endava.com -> edward-montoya

Used by all three skills' frontmatter-author guard. Prints the slug on stdout, or
exits non-zero with stderr error if git is unconfigured (NFR-R5).
"""

from __future__ import annotations

import re
import subprocess
import sys


def derive_slug(email: str) -> str:
    if "@" not in email:
        raise ValueError(f"git user.email is not a valid email: {email!r}")
    local = email.split("@", 1)[0].lower()
    slug = re.sub(r"[._]+", "-", local)
    slug = re.sub(r"[^a-z0-9-]", "", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    if not slug:
        raise ValueError(f"could not derive manager-id slug from email {email!r}")
    return slug


def resolve_manager_id() -> str:
    try:
        result = subprocess.run(
            ["git", "config", "--get", "user.email"],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            "git config user.email is unset — run `git config user.email <you>@endava.com`"
        ) from exc
    email = result.stdout.strip()
    if not email:
        raise RuntimeError(
            "git config user.email returned empty — run `git config user.email <you>@endava.com`"
        )
    return derive_slug(email)


def main() -> int:
    try:
        slug = resolve_manager_id()
    except (RuntimeError, ValueError) as exc:
        print(f"manager_id: {exc}", file=sys.stderr)
        return 1
    print(slug)
    return 0


if __name__ == "__main__":
    sys.exit(main())
