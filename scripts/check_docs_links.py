"""Validate internal Markdown links in maintained repository entry-point docs."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

DEFAULT_DOCS = (
    "README.md",
    "CONTRIBUTING.md",
    "docs/README.md",
    "docs/REPOSITORY_GOVERNANCE.md",
    "docs/archive/README.md",
    "docs/BRANCH_INVENTORY_2026-12-24.md",
)
MARKDOWN_LINK = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+[^)]*)?\)")


def find_broken_links(root: Path, files: tuple[str, ...] = DEFAULT_DOCS) -> list[str]:
    """Return missing or escaping local Markdown link targets."""
    root = root.resolve()
    errors: list[str] = []

    for relative_source in files:
        source = root / relative_source
        if not source.is_file():
            errors.append(f"{relative_source}: source document does not exist")
            continue

        for match in MARKDOWN_LINK.finditer(source.read_text(encoding="utf-8")):
            raw_url = match.group(1)
            parsed = urlsplit(raw_url)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue

            target_text = unquote(parsed.path)
            target = (
                root / target_text.lstrip("/")
                if target_text.startswith("/")
                else source.parent / target_text
            ).resolve()

            if not target.is_relative_to(root):
                errors.append(
                    f"{relative_source}: link escapes repository root: {raw_url}"
                )
            elif not target.exists():
                errors.append(
                    f"{relative_source}: linked path does not exist: {raw_url}"
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--files",
        nargs="+",
        default=list(DEFAULT_DOCS),
        help="Repository-relative Markdown files to validate.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    errors = find_broken_links(root, tuple(args.files))
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print(f"Validated internal Markdown links in {len(args.files)} documents.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
