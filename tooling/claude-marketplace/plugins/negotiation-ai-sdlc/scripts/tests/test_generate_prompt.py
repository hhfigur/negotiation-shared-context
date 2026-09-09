#!/usr/bin/env python3
"""Unit tests for generate_prompt.py.

All tests build a fresh, synthetic fake "shared-context root" under a TemporaryDirectory —
never a real entry under this repository's own sdlc/changes/ tree. Run with:

    python3 -m unittest discover -s tooling/claude-marketplace/plugins/negotiation-ai-sdlc/scripts/tests
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = THIS_DIR.parent
REAL_ROOT = SCRIPTS_DIR.parents[4]  # .../shared-context
REAL_VALIDATE_CHANGE = REAL_ROOT / "sdlc" / "scripts" / "validate_change.py"

spec = importlib.util.spec_from_file_location("generate_prompt", SCRIPTS_DIR / "generate_prompt.py")
gp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gp)


STAGE_CONTRACT_TEMPLATE = """schema_version: 1
stages:
  capture-intent:
    paired_skill: skills/capture-intent/SKILL.md
    paired_skill_revision: "{ci_hash}"
    required_artifacts: []
    context_class: none
    output_artifact: intent.md
    assurance_agents: []
  create-spec:
    paired_skill: skills/create-spec/SKILL.md
    paired_skill_revision: "{cs_hash}"
    required_artifacts: [intent.md:status:accepted]
    context_class: repository_evidence
    output_artifact: spec.md
    assurance_agents: [spec-critic]
  create-plan:
    paired_skill: skills/create-plan/SKILL.md
    paired_skill_revision: "{cp_hash}"
    required_artifacts: [intent.md:status:accepted, spec.md:status:accepted]
    context_class: repository_evidence
    output_artifact: plan.md
    assurance_agents: [plan-critic]
  verify-change:
    paired_skill: skills/verify-change/SKILL.md
    paired_skill_revision: "{vc_hash}"
    required_artifacts: [plan.md:status:accepted]
    context_class: repository_evidence
    output_artifact: verification.md
    assurance_agents: [verifier]
  fix-diagnosed-bug:
    paired_skill: skills/fix-diagnosed-bug/SKILL.md
    paired_skill_revision: "{fb_hash}"
    required_artifacts: [debug-evidence.md:fix_authorized:true]
    context_class: repository_evidence
    output_artifact: none
    assurance_agents: []
"""

MANIFEST_TEMPLATE = """schema_version: 1
stages:
  capture-intent:
    template: capture-intent.md
    template_id: capture-intent
    template_revision: "1.0.0"
    paired_skill: skills/capture-intent/SKILL.md
  create-spec:
    template: create-spec.md
    template_id: create-spec
    template_revision: "1.0.0"
    paired_skill: skills/create-spec/SKILL.md
  create-plan:
    template: create-plan.md
    template_id: create-plan
    template_revision: "1.0.0"
    paired_skill: skills/create-plan/SKILL.md
  verify-change:
    template: verify-change.md
    template_id: verify-change
    template_revision: "1.0.0"
    paired_skill: skills/verify-change/SKILL.md
  fix-diagnosed-bug:
    template: fix-diagnosed-bug.md
    template_id: fix-diagnosed-bug
    template_revision: "1.0.0"
    paired_skill: skills/fix-diagnosed-bug/SKILL.md
"""

SECTION_STUB = """## Stage purpose
Purpose text for {stage}.

## Selected embedded context
{slot}

## Referenced canonical paths
- references/GATE_MODEL.md

## Constraints
Constraint text.

## Required action
Do the thing.

## Stop condition / human gate
Stop here.
"""


def template_text(stage: str, slot: str = "None declared for this stage.", stage_contract_revision: str = "null") -> str:
    return (
        "---\n"
        f"template_id: {stage}\n"
        'version: "1.0.0"\n'
        f"stage_contract_revision: {stage_contract_revision}\n"
        "---\n"
        + SECTION_STUB.format(stage=stage, slot=slot)
    )


ARTIFACT_TEMPLATE = """---
artifact: {artifact}
change_id: "{change_id}"
status: {status}
{extra}
---

# {title}
"""


def run_git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


class FakeRootBuilder:
    """Builds a self-contained, synthetic shared-context root under a temp directory."""

    def __init__(self, tmp_path: Path, *, as_git_repo: bool = False):
        self.root = tmp_path
        self.plugin_root = self.root / "tooling" / "claude-marketplace" / "plugins" / "negotiation-ai-sdlc"
        self.as_git_repo = as_git_repo
        self._build_skeleton()

    def _build_skeleton(self) -> None:
        (self.root / "sdlc" / "scripts").mkdir(parents=True)
        shutil.copy(REAL_VALIDATE_CHANGE, self.root / "sdlc" / "scripts" / "validate_change.py")
        (self.root / "sdlc" / "changes").mkdir(parents=True)

        (self.plugin_root / "references").mkdir(parents=True)
        (self.plugin_root / "prompt-library" / "sdlc").mkdir(parents=True)
        (self.plugin_root / "skills").mkdir(parents=True)
        (self.plugin_root / ".claude-plugin").mkdir(parents=True)
        (self.plugin_root / ".claude-plugin" / "plugin.json").write_text(
            '{"name": "negotiation-ai-sdlc", "version": "0.2.0"}', encoding="utf-8"
        )

        for stage in ("capture-intent", "create-spec", "create-plan", "verify-change", "fix-diagnosed-bug"):
            skill_dir = self.plugin_root / "skills" / stage
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(f"# {stage} skill stub\n", encoding="utf-8")

        if self.as_git_repo:
            run_git(self.root, "init", "-q")
            run_git(self.root, "config", "user.email", "test@example.com")
            run_git(self.root, "config", "user.name", "Test")
            run_git(self.root, "add", "-A")
            run_git(self.root, "commit", "-q", "-m", "initial")

    def commit_hash_for(self, rel_path: Path) -> str:
        result = run_git(self.root, "log", "-1", "--format=%H", "--", str(rel_path))
        return result.stdout.strip()

    def write_stage_contract(self, **hashes: str) -> None:
        defaults = {"ci_hash": "", "cs_hash": "", "cp_hash": "", "vc_hash": "", "fb_hash": ""}
        defaults.update(hashes)
        (self.plugin_root / "references" / "STAGE_CONTRACT.yaml").write_text(
            STAGE_CONTRACT_TEMPLATE.format(**defaults), encoding="utf-8"
        )

    def write_manifest(self) -> None:
        (self.plugin_root / "prompt-library" / "sdlc" / "manifest.yaml").write_text(
            MANIFEST_TEMPLATE, encoding="utf-8"
        )

    def write_template(self, stage: str, **kwargs) -> None:
        (self.plugin_root / "prompt-library" / "sdlc" / f"{stage}.md").write_text(
            template_text(stage, **kwargs), encoding="utf-8"
        )

    def write_all_templates(self, **overrides) -> None:
        for stage in ("capture-intent", "create-spec", "create-plan", "verify-change", "fix-diagnosed-bug"):
            self.write_template(stage, **overrides.get(stage, {}))

    def write_repo_config(self, *, present: bool = True) -> None:
        if present:
            (self.root / ".sdlc").mkdir(exist_ok=True)
            (self.root / ".sdlc" / "config.local.yaml").write_text(
                "schema_version: 1\n"
                'frontend_path: "/tmp/fake-frontend"\n'
                'backend_path: "/tmp/fake-backend"\n',
                encoding="utf-8",
            )

    def change_dir(self, change_id: str) -> Path:
        d = self.root / "sdlc" / "changes" / change_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def write_artifact(self, change_id: str, filename: str, *, artifact: str, status: str, extra: str = "") -> Path:
        d = self.change_dir(change_id)
        path = d / filename
        path.write_text(
            ARTIFACT_TEMPLATE.format(
                artifact=artifact, change_id=change_id, status=status, extra=extra, title=filename
            ),
            encoding="utf-8",
        )
        return path


def generate(root: Path, change_id: str, stage: str) -> tuple[int, str, str]:
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "generate_prompt.py"),
            "--root",
            str(root),
            "--change-id",
            change_id,
            "--stage",
            stage,
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout, result.stderr


class GenerationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fake = FakeRootBuilder(self.root)
        self.fake.write_stage_contract()
        self.fake.write_manifest()
        self.fake.write_all_templates()
        self.fake.write_repo_config()

    # --- valid generation ---

    def test_generation_valid_create_spec(self) -> None:
        self.fake.write_artifact(
            "20260101-fixture", "intent.md", artifact="intent", status="accepted",
            extra='accepted_by: "Tester"\naccepted_at: "2026-01-01"',
        )
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 0, err)
        output_path = Path(out.strip())
        self.assertTrue(output_path.is_file())
        content = output_path.read_text(encoding="utf-8")
        for field in (
            'change_id: "20260101-fixture"', 'stage: "create-spec"', "template_id:",
            "template_revision:", "generator_version:", "generated_at:", "upstream_artifacts:",
            "drift_warning:",
        ):
            self.assertIn(field, content)
        self.assertIn("DERIVED / NON-CANONICAL", content)

    def test_generation_valid_create_plan(self) -> None:
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="accepted")
        self.fake.write_artifact("20260101-fixture", "spec.md", artifact="specification", status="accepted")
        code, out, err = generate(self.root, "20260101-fixture", "create-plan")
        self.assertEqual(code, 0, err)
        self.assertTrue(Path(out.strip()).is_file())

    def test_generation_valid_verify_change(self) -> None:
        self.fake.write_artifact("20260101-fixture", "plan.md", artifact="implementation_plan", status="accepted")
        code, out, err = generate(self.root, "20260101-fixture", "verify-change")
        self.assertEqual(code, 0, err)
        self.assertTrue(Path(out.strip()).is_file())

    def test_generation_capture_intent_new(self) -> None:
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        self.assertTrue(Path(out.strip()).is_file())

    # --- refusals ---

    def test_refuse_unknown_change(self) -> None:
        code, out, err = generate(self.root, "20260101-does-not-exist", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("REFUSED", err)
        self.assertIn("not found", err)

    def test_refuse_path_traversal_change_id(self) -> None:
        # plan-critic-equivalent implementation review finding: a malformed change ID must be
        # refused before any path is constructed, for every stage — including capture-intent,
        # which otherwise skips the "must already exist" check for the NEW-change case.
        code, out, err = generate(self.root, "../../escaped-dir", "capture-intent")
        self.assertEqual(code, 1)
        self.assertIn("not a valid change ID", err)
        self.assertFalse((self.root.parent.parent / "escaped-dir").exists())

    def test_refuse_invalid_stage(self) -> None:
        self.fake.change_dir("20260101-fixture")
        code, out, err = generate(self.root, "20260101-fixture", "not-a-real-stage")
        self.assertEqual(code, 1)
        self.assertIn("no Stage Contract entry", err)

    def test_refuse_unaccepted_prerequisite(self) -> None:
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="draft")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("required gate not passed", err)

    def test_refuse_missing_artifact(self) -> None:
        self.fake.change_dir("20260101-fixture")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("does not exist for this change", err)

    def test_refuse_malformed_frontmatter(self) -> None:
        d = self.fake.change_dir("20260101-fixture")
        (d / "intent.md").write_text("---\n  bad: indented\n---\n# X\n", encoding="utf-8")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("could not parse frontmatter", err)

    def test_refuse_missing_template(self) -> None:
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="accepted")
        (self.fake.plugin_root / "prompt-library" / "sdlc" / "create-spec.md").unlink()
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("no template registered", err)

    def test_refuse_invalid_template_metadata_manifest(self) -> None:
        bad_manifest = MANIFEST_TEMPLATE.replace("    template_id: create-spec\n", "")
        (self.fake.plugin_root / "prompt-library" / "sdlc" / "manifest.yaml").write_text(bad_manifest, encoding="utf-8")
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="accepted")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("missing required field", err)

    def test_refuse_invalid_template_metadata_stage_contract(self) -> None:
        self.fake.change_dir("20260101-fixture")
        code, out, err = generate(self.root, "20260101-fixture", "no-such-stage")
        self.assertEqual(code, 1)
        self.assertIn("no Stage Contract entry", err)

    def test_refuse_missing_repository_config(self) -> None:
        (self.root / ".sdlc" / "config.local.yaml").unlink()
        self.fake.write_artifact(
            "20260101-fixture", "intent.md", artifact="intent", status="accepted",
        )
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("missing or incomplete", err)

    def test_refuse_unauthorized_context_slot(self) -> None:
        self.fake.write_template("create-spec", slot="{{context:spec.md:status}}")
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="accepted")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("does not authorize", err)

    # --- determinism / boundaries ---

    def test_deterministic_regeneration(self) -> None:
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="accepted")
        code1, out1, err1 = generate(self.root, "20260101-fixture", "create-spec")
        code2, out2, err2 = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual((code1, code2), (0, 0), (err1, err2))
        text1 = Path(out1.strip()).read_text(encoding="utf-8")
        text2 = Path(out2.strip()).read_text(encoding="utf-8")
        strip_provenance = lambda t: t.split("---\n", 2)[2]  # noqa: E731
        self.assertEqual(strip_provenance(text1), strip_provenance(text2))

    def test_repository_boundary_not_read(self) -> None:
        # capture-intent declares context_class: none — no repo config should even be consulted.
        (self.root / ".sdlc" / "config.local.yaml").unlink()
        code, out, err = generate(self.root, "20269999-brand-new-2", "capture-intent")
        self.assertEqual(code, 0, err)

    def test_no_canonical_mutation(self) -> None:
        artifact = self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="accepted")
        before = artifact.read_text(encoding="utf-8")
        before_mtime = artifact.stat().st_mtime
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 0, err)
        after = artifact.read_text(encoding="utf-8")
        self.assertEqual(before, after)
        self.assertEqual(before_mtime, artifact.stat().st_mtime)

    def test_generated_prompt_gitignore_pattern(self) -> None:
        result = subprocess.run(
            ["git", "-C", str(REAL_ROOT), "check-ignore", "sdlc/changes/some-placeholder-id/generated-prompts/x.md"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0)


class StageContractLoadingTests(unittest.TestCase):
    def test_stage_contract_loads_all_stages(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        fake = FakeRootBuilder(root)
        fake.write_stage_contract()
        vc_spec = importlib.util.spec_from_file_location("vc", root / "sdlc" / "scripts" / "validate_change.py")
        vc = importlib.util.module_from_spec(vc_spec)
        vc_spec.loader.exec_module(vc)
        text = (fake.plugin_root / "references" / "STAGE_CONTRACT.yaml").read_text(encoding="utf-8")
        parsed = gp.parse_stage_yaml(text, vc.parse_simple_scalar)
        self.assertEqual(len(parsed["stages"]), 5)
        for stage, entry in parsed["stages"].items():
            self.assertIsInstance(entry["required_artifacts"], list)
            for triple in entry["required_artifacts"]:
                path, field, value = gp.split_triple(triple, stage)
                self.assertTrue(path and field and value)


class DriftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fake = FakeRootBuilder(self.root, as_git_repo=True)

    def _write_all(self, ci_hash: str) -> None:
        self.fake.write_stage_contract(ci_hash=ci_hash)
        self.fake.write_manifest()
        self.fake.write_all_templates()
        self.fake.write_repo_config()
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "second")

    def test_drift_warning_skill_vs_stage_contract_hash_mismatch(self) -> None:
        self._write_all(ci_hash="0" * 40)  # deliberately wrong hash
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        content = Path(out.strip()).read_text(encoding="utf-8")
        self.assertIn("drift_warning: true", content)
        self.assertIn("stage_contract_vs_skill", content)

    def test_drift_warning_template_vs_stage_contract_hash_mismatch(self) -> None:
        real_hash = self.fake.commit_hash_for(Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/skills/capture-intent/SKILL.md"))
        self.fake.write_stage_contract(ci_hash="")  # commit first pass without hash yet
        self.fake.write_manifest()
        self.fake.write_all_templates()
        self.fake.write_repo_config()
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "first")
        sc_hash = self.fake.commit_hash_for(Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/STAGE_CONTRACT.yaml"))
        # Now fix stage contract with the correct skill hash, but leave the template's
        # recorded stage_contract_revision pointing at the OLD (pre-fix) commit.
        self.fake.write_stage_contract(ci_hash=real_hash)
        self.fake.write_template("capture-intent", stage_contract_revision=f'"{sc_hash}"')
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "update stage contract")
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        content = Path(out.strip()).read_text(encoding="utf-8")
        self.assertIn("drift_warning: true", content)
        self.assertIn("template_vs_stage_contract", content)

    def test_drift_warning_on_dirty_tree(self) -> None:
        real_hash = self.fake.commit_hash_for(Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/skills/capture-intent/SKILL.md"))
        self._write_all(ci_hash=real_hash)
        # Dirty the paired SKILL.md after committing.
        skill_path = self.fake.plugin_root / "skills" / "capture-intent" / "SKILL.md"
        skill_path.write_text(skill_path.read_text(encoding="utf-8") + "\nlocal edit\n", encoding="utf-8")
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        content = Path(out.strip()).read_text(encoding="utf-8")
        self.assertIn("drift_warning: true", content)
        self.assertIn("uncommitted local changes", content)

    def test_drift_warning_on_missing_git_history(self) -> None:
        # Non-git fixture: every drift check reports "unavailable".
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        fake = FakeRootBuilder(root, as_git_repo=False)
        fake.write_stage_contract()
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        code, out, err = generate(root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        content = Path(out.strip()).read_text(encoding="utf-8")
        self.assertIn("drift_warning: true", content)
        self.assertIn("unavailable", content)

    def test_drift_warning_two_independent_warnings(self) -> None:
        self._write_all(ci_hash="0" * 40)  # Link 1 will mismatch
        # Leave template's stage_contract_revision as null -> Link 2 also reports unavailable/mismatch.
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        content = Path(out.strip()).read_text(encoding="utf-8")
        # VF-002 remediation: drift details are flat `- link: "..."` mappings, not Python dict
        # reprs — two distinct entries under one `drift_details:` list, not two merged/duplicated.
        self.assertEqual(content.count('  - link: "'), 2)
        self.assertNotIn("{'link':", content)

    def test_drift_provenance_structurally_valid_no_drift(self) -> None:
        # VF-002 regression: the no-drift case must be unambiguous, valid YAML shape —
        # drift_warning is a bare boolean on its own line, drift_details is an explicit
        # empty list, never omitted or left implicit. Requires a fully-committed, fully
        # cross-referenced git fixture (both drift links genuinely clean), not the
        # never-committed default fixture the other tests use.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        fake = FakeRootBuilder(root, as_git_repo=True)
        skill_hash = fake.commit_hash_for(
            Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/skills/capture-intent/SKILL.md")
        )
        fake.write_stage_contract(ci_hash=skill_hash)
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        run_git(root, "add", "-A")
        run_git(root, "commit", "-q", "-m", "stage contract with real skill hash")
        sc_hash = fake.commit_hash_for(
            Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/STAGE_CONTRACT.yaml")
        )
        fake.write_template("capture-intent", stage_contract_revision=f'"{sc_hash}"')
        run_git(root, "add", "-A")
        run_git(root, "commit", "-q", "-m", "template with real stage contract hash")

        code, out, err = generate(root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        lines = Path(out.strip()).read_text(encoding="utf-8").splitlines()
        idx = lines.index("drift_warning: false")
        self.assertEqual(lines[idx + 1], "drift_details: []")
        # No stray indented sequence item ever follows a false drift_warning.
        self.assertNotEqual(lines[idx + 2].lstrip()[:2] if idx + 2 < len(lines) else "", "- ")

    def test_drift_provenance_structurally_valid_with_drift(self) -> None:
        # VF-002 regression: when drift is present, drift_warning is still a bare boolean
        # (never followed by a sibling sequence on the same key), and every drift_details
        # entry is a flat, deterministic `- link: "..."` mapping — never a Python dict repr,
        # never missing the entries it should have.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        fake = FakeRootBuilder(root, as_git_repo=False)  # non-git -> guaranteed drift on both links
        fake.write_stage_contract()
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        code, out, err = generate(root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        lines = Path(out.strip()).read_text(encoding="utf-8").splitlines()
        idx = lines.index("drift_warning: true")
        self.assertEqual(lines[idx + 1], "drift_details:")
        detail_lines = []
        i = idx + 2
        while i < len(lines) and (lines[i].startswith("  - ") or lines[i].startswith("    ")):
            detail_lines.append(lines[i])
            i += 1
        self.assertGreater(len(detail_lines), 0)
        for line in detail_lines:
            self.assertNotIn("{'link':", line)
        # Exactly one link-detection line per drift entry (capture-intent has one paired
        # Skill -> Link 1 unavailable, plus Link 2 unavailable -> two entries expected).
        self.assertEqual(sum(1 for line in detail_lines if line.strip().startswith("- link:")), 2)


if __name__ == "__main__":
    unittest.main()
