#!/usr/bin/env python3
"""Deterministically stamp STAGE_CONTRACT.yaml's current committed git revision into every
prompt-library template's `stage_contract_revision` frontmatter field (Drift Link 2).

RF-002 remediation (deterministic-remediation fast path, authorized 2026-09-09): all nine
shipped templates recorded `stage_contract_revision: null`, because they were committed in the
same commit as `STAGE_CONTRACT.yaml` itself -- no template can record a commit's own hash
before that commit exists. This makes stamping an inherently POST-commit, two-step process:

  1. Commit whatever change touches `STAGE_CONTRACT.yaml` on its own (or together with other
     non-template files).
  2. Run this script, then commit the templates it changed as a small, separate follow-up
     commit.

Running this while `STAGE_CONTRACT.yaml` has uncommitted changes, or before it has any commit
history at all, would stamp a hash that is already wrong or about to go stale -- both refuse
cleanly rather than writing a value that immediately drifts again. This is intentionally not
run automatically by `generate_prompt.py` or by any lifecycle Skill; it is a maintainer action,
documented in `references/PROMPT_LIBRARY.md`.

Zero-dependency by design (Python standard library only, plus the `git` executable).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

STAGE_CONTRACT_REL = Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/STAGE_CONTRACT.yaml")
TEMPLATES_DIR_REL = Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/prompt-library/sdlc")

REVISION_LINE_RE = re.compile(r"^stage_contract_revision:.*$", re.MULTILINE)


class StampError(Exception):
    """Raised for any refusal condition. Caught only in main()."""


def git_output(root: Path, args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise StampError(f"git is unavailable: {exc}") from exc
    if result.returncode != 0:
        raise StampError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def current_committed_hash(root: Path, rel: Path) -> str:
    """Return the current committed git hash for `rel`, refusing if it has uncommitted
    changes (would immediately go stale) or no commit history at all (nothing to stamp)."""
    dirty = git_output(root, ["status", "--porcelain", "--", str(rel)])
    if dirty:
        raise StampError(
            f"{rel} has uncommitted changes — commit it first, then re-run this script. "
            "Stamping now would record a hash that is already about to change."
        )
    commit_hash = git_output(root, ["log", "-1", "--format=%H", "--", str(rel)])
    if not commit_hash:
        raise StampError(f"{rel} has no commit history — commit it first, then re-run this script.")
    return commit_hash


def stamp_template(path: Path, revision_hash: str) -> bool:
    """Rewrite the file's `stage_contract_revision:` frontmatter line in place, leaving every
    other line untouched. Returns True if the file's content actually changed (idempotent: a
    template already stamped with the current hash is left alone and reported unchanged)."""
    text = path.read_text(encoding="utf-8")
    if not REVISION_LINE_RE.search(text):
        raise StampError(f"{path}: no 'stage_contract_revision:' frontmatter line found")
    new_line = f'stage_contract_revision: "{revision_hash}"'
    new_text = REVISION_LINE_RE.sub(new_line, text, count=1)
    if new_text == text:
        return False
    path.write_text(new_text, encoding="utf-8")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: stamp_stage_contract_revision.py <shared-context-root>", file=sys.stderr)
        return 2
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        print(f"ERROR: --root is not a directory: {root}", file=sys.stderr)
        return 2

    try:
        revision_hash = current_committed_hash(root, STAGE_CONTRACT_REL)
        templates_dir = root / TEMPLATES_DIR_REL
        template_paths = sorted(templates_dir.glob("*.md"))
        if not template_paths:
            raise StampError(f"no templates found under {templates_dir}")
        changed: list[Path] = []
        for template_path in template_paths:
            if stamp_template(template_path, revision_hash):
                changed.append(template_path.relative_to(root))
    except StampError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1

    print(f"Stamped stage_contract_revision={revision_hash!r} — {len(template_paths)} template(s) checked.")
    if changed:
        print("Changed:")
        for p in changed:
            print(f"  {p}")
        print("Commit the changed template(s) now, as a follow-up to the STAGE_CONTRACT.yaml commit.")
    else:
        print("No changes needed — every template already records the current revision.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
