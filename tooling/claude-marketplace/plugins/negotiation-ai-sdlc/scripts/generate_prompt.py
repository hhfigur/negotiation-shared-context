#!/usr/bin/env python3
"""Deterministically generate a stage-specific, disposable prompt from canonical SDLC state.

Zero-dependency by design (Python standard library only, plus the `git` executable for drift
detection). This intentionally does not implement a general YAML parser — see
`parse_stage_yaml` for the exact, documented scope and limits of what is parsed.

Source-of-truth invariant (owner architecture direction, 2026-09-08): this script MUST NOT
derive lifecycle eligibility, required upstream artifacts, required gate states, or allowed
context classes from any `SKILL.md` file. Those decisions come exclusively from
`references/STAGE_CONTRACT.yaml`. A paired `SKILL.md` is used only for its file path (identity)
and its git revision (drift detection) — its content is never read for eligibility purposes.

`spec.md` for change `20260908-sdlc-prompt-templates` is design-time-only guidance that
produced this script; it is never read at runtime and is not imported/referenced here.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STAGE_CONTRACT_REL = Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/STAGE_CONTRACT.yaml")
MANIFEST_REL = Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/prompt-library/sdlc/manifest.yaml")
TEMPLATES_DIR_REL = Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/prompt-library/sdlc")
PLUGIN_ROOT_REL = Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc")
PLUGIN_JSON_REL = Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/.claude-plugin/plugin.json")
VALIDATE_CHANGE_REL = Path("sdlc/scripts/validate_change.py")
REPO_CONFIG_REL = Path(".sdlc/config.local.yaml")

CONTEXT_SLOT_RE = re.compile(r"\{\{context:([^:}]+):([^:}]+)\}\}")
# RF-004 remediation (deterministic-remediation fast path, authorized 2026-09-09): a stage
# identifier must look like one before it is ever compared against the Stage Contract's keys
# or interpolated into an output filename — mirrors CHANGE_ID_RE's placement and intent. This
# does not replace the dict-membership check against `stages` below (that remains the sole
# eligibility authority); it is a defense-in-depth format guard applied earlier, so no
# path-like value (`../..`, `foo/bar`, absolute paths) ever reaches a filesystem-derived string.
STAGE_ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
SECTION_HEADINGS = (
    "## Stage purpose",
    "## Selected embedded context",
    "## Referenced canonical paths",
    "## Constraints",
    "## Required action",
    "## Stop condition / human gate",
)


class RefusalError(Exception):
    """Raised for any governed refusal condition. Caught only in main()."""


def load_validate_change_module(root: Path):
    """Import sdlc/scripts/validate_change.py by path, resolved via the given root.

    Not a bare `import` statement: this script lives inside the plugin directory, with no
    guaranteed relative path to sdlc/scripts/ without an already-resolved shared-context root.
    """
    path = root / VALIDATE_CHANGE_REL
    if not path.is_file():
        raise RefusalError(f"could not locate {VALIDATE_CHANGE_REL} under resolved root {root}")
    spec = importlib.util.spec_from_file_location("validate_change", path)
    if spec is None or spec.loader is None:
        raise RefusalError(f"could not load module spec for {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_stage_yaml(text: str, parse_simple_scalar) -> dict[str, Any]:
    """Parse the narrow 3-level shape shared by STAGE_CONTRACT.yaml and manifest.yaml.

    Level 0 (column 0): top-level scalar keys (e.g. `schema_version: 1`) and the bare `stages:`
    marker. Level 1 (column 2): a stage name with no value (e.g. `  create-spec:`). Level 2
    (column 4): flat `field: value` pairs, where value may be a scalar or a single-level flow
    sequence (delegated to `parse_simple_scalar`, reused from validate_change.py). This is not a
    general YAML parser — any other shape raises ValueError naming the offending line.
    """
    result: dict[str, Any] = {}
    stages: dict[str, dict[str, Any]] = {}
    current_stage: str | None = None

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = line.strip()

        if indent == 0:
            if content == "stages:":
                current_stage = None
                continue
            key, sep, val = content.partition(":")
            if not sep:
                raise ValueError(f"line {lineno}: expected 'key: value', got: {line!r}")
            result[key.strip()] = parse_simple_scalar(val)
            current_stage = None
            continue

        if indent == 2:
            key, sep, val = content.partition(":")
            if not sep:
                raise ValueError(f"line {lineno}: expected stage 'name:', got: {line!r}")
            if val.strip():
                raise ValueError(f"line {lineno}: stage line must not carry a value: {line!r}")
            current_stage = key.strip()
            stages[current_stage] = {}
            continue

        if indent == 4:
            if current_stage is None:
                raise ValueError(f"line {lineno}: field outside any stage block: {line!r}")
            key, sep, val = content.partition(":")
            if not sep:
                raise ValueError(f"line {lineno}: expected 'field: value', got: {line!r}")
            stages[current_stage][key.strip()] = parse_simple_scalar(val)
            continue

        raise ValueError(f"line {lineno}: unsupported indentation ({indent} spaces): {line!r}")

    result["stages"] = stages
    return result


def split_triple(entry: str, lineno_context: str) -> tuple[str, str, str]:
    parts = entry.split(":", 2)
    if len(parts) != 3:
        raise RefusalError(
            f"malformed required_artifacts entry in {lineno_context}: {entry!r} "
            "(expected 'path:field:value')"
        )
    return parts[0], parts[1], parts[2]


def accepted_values(expected_spec: str) -> tuple[str, ...]:
    """RF-001 remediation (deterministic-remediation fast path, authorized 2026-09-09).

    A required_artifacts triple's value component may name more than one explicit, literal
    accepted value, separated by `|` (e.g. `pass|pass_with_limitations`). This is a
    generalization of exact-match, not a truthiness rule: the actual value must still equal
    one of these named literals exactly (case-insensitively — see `normalize_value`); no
    prefix/substring/prose inference is performed. A spec with no `|` is just a one-element
    tuple, so every existing single-value entry keeps its exact prior semantics.
    """
    return tuple(normalize_value(v) for v in expected_spec.split("|") if v.strip())


def normalize_value(value: str) -> str:
    """Case-fold a gate value for comparison, matching sdlc/scripts/validate_change.py's own
    `normalized()` convention (already used for these same fields elsewhere in this pipeline:
    e.g. its verification-result and review-recommendation checks) — not a new convention
    invented here."""
    return value.strip().lower()


def resolve_contained(base: Path, rel: str, description: str) -> Path:
    """RF-003 remediation (deterministic-remediation fast path, authorized 2026-09-09).

    Resolve `rel` under `base` and refuse if the result would escape `base` — whether via an
    absolute-path override (Python's `Path.__truediv__` silently discards `base` when `rel` is
    absolute), a `..` traversal, or a symlink component that resolves outside `base`. `base`
    itself is not required to exist for this check; `rel` need not exist either (existence is
    checked separately by the caller) — only path *containment* is verified here.
    """
    candidate = base / rel
    resolved = candidate.resolve(strict=False)
    base_resolved = base.resolve(strict=False)
    try:
        resolved.relative_to(base_resolved)
    except ValueError:
        raise RefusalError(
            f"{description} path {rel!r} escapes its authorized root ({base_resolved})"
        )
    return resolved


def git_output(root: Path, args: list[str]) -> tuple[bool, str]:
    """Run a git command with cwd=root. Returns (available, stdout) — available=False on any
    failure (git missing, no history, not a repo) rather than raising, since drift detection
    treats every such case as a non-blocking, visible warning, never a hard error."""
    try:
        result = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return False, ""
    if result.returncode != 0:
        return False, ""
    return True, result.stdout.strip()


def check_drift_link(root: Path, path: Path, recorded_hash: Any, link_name: str) -> dict[str, Any] | None:
    """Check one drift link (Stage-Contract-vs-Skill, or Template-vs-Stage-Contract).

    Returns None if no drift is detected, or a dict describing the warning otherwise. Never
    raises — an unavailable git history is itself a (non-blocking) drift-warning case, not a
    refusal, per the accepted non-blocking v1 contract.
    """
    rel = path.relative_to(root) if path.is_absolute() else path
    dirty_ok, dirty_out = git_output(root, ["status", "--porcelain", "--", str(rel)])
    if dirty_ok and dirty_out.strip():
        return {
            "link": link_name,
            "reason": f"uncommitted local changes to {rel}",
        }
    log_ok, log_out = git_output(root, ["log", "-1", "--format=%H", "--", str(rel)])
    if not log_ok or not log_out:
        return {
            "link": link_name,
            "reason": f"git history unavailable for {rel} — drift cannot be verified",
        }
    current_hash = log_out
    recorded = None if recorded_hash in (None, "none") else str(recorded_hash)
    if recorded is None or recorded != current_hash:
        return {
            "link": link_name,
            "recorded_hash": recorded,
            "current_hash": current_hash,
        }
    return None


def extract_sections(body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    for line in body.splitlines():
        if line.strip() in SECTION_HEADINGS:
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            current = line.strip()
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf).strip()
    missing = [h for h in SECTION_HEADINGS if h not in sections]
    if missing:
        raise RefusalError(f"template is missing required section(s): {', '.join(missing)}")
    return sections


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a stage-specific, disposable prompt from canonical SDLC state."
    )
    parser.add_argument("--root", required=True, type=Path, help="Resolved absolute shared-context root.")
    parser.add_argument("--change-id", required=True, dest="change_id")
    parser.add_argument("--stage", required=True)
    args = parser.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        print(f"ERROR: --root is not a directory: {root}", file=sys.stderr)
        return 2

    try:
        vc = load_validate_change_module(root)

        if not vc.CHANGE_ID_RE.fullmatch(args.change_id):
            raise RefusalError(
                f"change '{args.change_id}' is not a valid change ID "
                f"(expected {vc.CHANGE_ID_RE.pattern!r}) — refused before resolving any path"
            )

        if not STAGE_ID_RE.fullmatch(args.stage):
            raise RefusalError(
                f"stage '{args.stage}' is not a valid stage identifier "
                f"(expected {STAGE_ID_RE.pattern!r}) — refused before resolving any path"
            )

        stage_contract_path = root / STAGE_CONTRACT_REL
        if not stage_contract_path.is_file():
            raise RefusalError(f"Stage Contract not found at {STAGE_CONTRACT_REL}")
        try:
            stage_contract = parse_stage_yaml(
                stage_contract_path.read_text(encoding="utf-8"), vc.parse_simple_scalar
            )
        except ValueError as exc:
            raise RefusalError(f"could not parse Stage Contract: {exc}") from exc

        stages = stage_contract.get("stages", {})
        if args.stage not in stages:
            raise RefusalError(f"no Stage Contract entry for stage '{args.stage}'")
        contract_entry = stages[args.stage]

        required_fields = (
            "paired_skill",
            "paired_skill_revision",
            "required_artifacts",
            "context_class",
            "output_artifact",
            "assurance_agents",
        )
        missing_fields = [f for f in required_fields if f not in contract_entry]
        if missing_fields:
            raise RefusalError(
                f"Stage Contract entry for '{args.stage}' is missing field(s): {', '.join(missing_fields)}"
            )

        context_class = contract_entry["context_class"]
        if context_class not in ("none", "repository_evidence"):
            raise RefusalError(
                f"Stage Contract declares unknown context class '{context_class}' for stage '{args.stage}'"
            )

        change_dir = root / "sdlc" / "changes" / args.change_id
        if args.stage != "capture-intent" and not change_dir.is_dir():
            raise RefusalError(f"change '{args.change_id}' not found under sdlc/changes/")

        upstream_artifacts: list[dict[str, Any]] = []
        resolved_fields: dict[tuple[str, str], str] = {}
        for entry in contract_entry["required_artifacts"]:
            art_path, field, expected_value = split_triple(entry, f"stage '{args.stage}'")
            artifact_file = resolve_contained(change_dir, art_path, "required artifact")
            if not artifact_file.is_file():
                raise RefusalError(f"required artifact '{art_path}' does not exist for this change")
            try:
                frontmatter, _ = vc.parse_frontmatter(artifact_file)
            except vc.FrontmatterError as exc:
                raise RefusalError(f"could not parse frontmatter of '{art_path}': {exc}") from exc
            actual_value = frontmatter.get(field)
            actual_str = "true" if actual_value is True else ("false" if actual_value is False else str(actual_value))
            expected = accepted_values(expected_value)
            if normalize_value(actual_str) not in expected:
                raise RefusalError(
                    f"required gate not passed: '{art_path}' {field} is '{actual_str}', "
                    f"need one of {list(expected)!r}"
                )
            resolved_fields[(art_path, field)] = actual_str
            upstream_artifacts.append(
                {
                    "path": art_path,
                    "status": frontmatter.get("status"),
                    "accepted_by": frontmatter.get("accepted_by"),
                    "accepted_at": frontmatter.get("accepted_at"),
                }
            )

        if context_class == "repository_evidence":
            config_path = root / REPO_CONFIG_REL
            if not config_path.is_file():
                raise RefusalError(
                    f"stage '{args.stage}' needs repository context but "
                    f"'{root}/{REPO_CONFIG_REL}' is missing or incomplete"
                )
            config_fm = vc.parse_simple_frontmatter(config_path.read_text(encoding="utf-8"))
            if not config_fm.get("frontend_path") or not config_fm.get("backend_path"):
                raise RefusalError(
                    f"stage '{args.stage}' needs repository context but "
                    f"'{root}/{REPO_CONFIG_REL}' is missing or incomplete"
                )

        manifest_path = root / MANIFEST_REL
        if not manifest_path.is_file():
            raise RefusalError(f"no template registered for stage '{args.stage}' (manifest missing)")
        try:
            manifest = parse_stage_yaml(
                manifest_path.read_text(encoding="utf-8"), vc.parse_simple_scalar
            )
        except ValueError as exc:
            raise RefusalError(f"could not parse template manifest: {exc}") from exc

        manifest_stages = manifest.get("stages", {})
        if args.stage not in manifest_stages:
            raise RefusalError(f"no template registered for stage '{args.stage}'")
        manifest_entry = manifest_stages[args.stage]

        manifest_required = ("template", "template_id", "template_revision", "paired_skill")
        missing_manifest = [f for f in manifest_required if f not in manifest_entry]
        if missing_manifest:
            raise RefusalError(
                f"template '{args.stage}' manifest entry is missing required field "
                f"'{missing_manifest[0]}'"
            )

        template_path = resolve_contained(root / TEMPLATES_DIR_REL, manifest_entry["template"], "template")
        if not template_path.is_file():
            raise RefusalError(f"no template registered for stage '{args.stage}'")

        try:
            template_fm, template_body = vc.parse_frontmatter(template_path)
        except vc.FrontmatterError as exc:
            raise RefusalError(f"could not parse frontmatter of template '{args.stage}': {exc}") from exc

        sections = extract_sections(template_body)

        required_lookup = {
            (p, f) for p, f, _v in (split_triple(e, args.stage) for e in contract_entry["required_artifacts"])
        }

        def resolve_slot(match: re.Match) -> str:
            slot_path, slot_field = match.group(1), match.group(2)
            if (slot_path, slot_field) not in required_lookup:
                raise RefusalError(
                    f"template '{args.stage}' declares a context slot for "
                    f"'{slot_path}:{slot_field}', which the Stage Contract does not authorize "
                    "for this stage"
                )
            return resolved_fields.get((slot_path, slot_field), "")

        selected_embedded_context = CONTEXT_SLOT_RE.sub(resolve_slot, sections["## Selected embedded context"])

        # Drift detection — two independent, one-directional, acyclic links. Neither reads
        # spec.md or any other change-scoped artifact; both compare only permanent plugin files.
        drift_entries: list[dict[str, Any]] = []
        paired_skill = contract_entry["paired_skill"]
        if paired_skill != "none":
            link1 = check_drift_link(
                root,
                root / PLUGIN_ROOT_REL / paired_skill,
                contract_entry["paired_skill_revision"],
                "stage_contract_vs_skill",
            )
            if link1:
                drift_entries.append(link1)
        link2 = check_drift_link(
            root,
            root / STAGE_CONTRACT_REL,
            template_fm.get("stage_contract_revision"),
            "template_vs_stage_contract",
        )
        if link2:
            drift_entries.append(link2)

        plugin_json_path = root / PLUGIN_JSON_REL
        generator_version = json.loads(plugin_json_path.read_text(encoding="utf-8")).get("version", "unknown")

        generated_at_dt = datetime.now(timezone.utc)
        generated_at = generated_at_dt.isoformat()
        generated_at_for_filename = generated_at_dt.strftime("%Y%m%dT%H%M%SZ")

        provenance_lines = [
            "---",
            f'change_id: "{args.change_id}"',
            f'stage: "{args.stage}"',
            f'template_id: "{manifest_entry["template_id"]}"',
            f'template_revision: "{manifest_entry["template_revision"]}"',
            f'generator_version: "{generator_version}"',
            f'generated_at: "{generated_at}"',
            "upstream_artifacts:",
        ]
        if upstream_artifacts:
            for art in upstream_artifacts:
                provenance_lines.append(f'  - path: "{art["path"]}"')
                provenance_lines.append(f'    status: "{art["status"]}"')
                provenance_lines.append(f'    accepted_by: {art["accepted_by"]!r}')
                provenance_lines.append(f'    accepted_at: {art["accepted_at"]!r}')
        else:
            provenance_lines[-1] = "upstream_artifacts: []"
        # VF-002 remediation (deterministic-remediation fast path, authorized 2026-09-09):
        # `drift_warning` stays a clean boolean scalar; explanatory detail moves to its own
        # `drift_details` list key (always present, empty when there is no drift) so the
        # block is valid, unambiguous YAML shape in both the drift and no-drift case — never
        # a scalar key followed by sibling sequence items. Each entry uses the same flat
        # `key: value` mapping style already used for `upstream_artifacts`, not a Python
        # dict repr.
        provenance_lines.append(f"drift_warning: {'true' if drift_entries else 'false'}")
        provenance_lines.append("drift_details:")
        if drift_entries:
            for d in drift_entries:
                provenance_lines.append(f'  - link: "{d["link"]}"')
                if "reason" in d:
                    provenance_lines.append(f'    reason: "{d["reason"]}"')
                if "recorded_hash" in d:
                    recorded = "null" if d["recorded_hash"] is None else f'"{d["recorded_hash"]}"'
                    provenance_lines.append(f"    recorded_hash: {recorded}")
                    provenance_lines.append(f'    current_hash: "{d["current_hash"]}"')
        else:
            provenance_lines[-1] = "drift_details: []"
        provenance_lines.append("---")

        body_lines = [
            "",
            f'# DERIVED / NON-CANONICAL — generated prompt for stage "{args.stage}"',
            "",
            "This file is a disposable, regenerable execution artifact. It is never canonical "
            "lifecycle state. Canonical state remains under `sdlc/changes/<id>/`. Running this "
            "prompt's instructions is a separate, explicit action you must take — generating "
            "this file does not execute, accept, or advance anything.",
            "",
            "## Stage purpose",
            sections["## Stage purpose"],
            "",
            "## Authoritative upstream references",
        ]
        if upstream_artifacts:
            for art in upstream_artifacts:
                body_lines.append(f"- `{art['path']}` (status: {art['status']})")
        else:
            body_lines.append("None required for this stage.")
        body_lines += [
            "",
            "## Selected embedded context",
            selected_embedded_context or "None declared for this stage.",
            "",
            "## Referenced canonical paths",
            sections["## Referenced canonical paths"],
            "",
            "## Constraints",
            sections["## Constraints"],
            "",
            "## Required action",
            sections["## Required action"],
            "",
            "## Stop condition / human gate",
            sections["## Stop condition / human gate"],
            "",
        ]

        output_text = "\n".join(provenance_lines) + "\n" + "\n".join(body_lines)

        output_dir = change_dir / "generated-prompts"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{args.stage}-{generated_at_for_filename}.md"
        output_path.write_text(output_text, encoding="utf-8")

        print(str(output_path))
        return 0

    except RefusalError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
