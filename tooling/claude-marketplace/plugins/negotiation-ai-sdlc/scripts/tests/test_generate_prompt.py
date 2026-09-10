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

stamp_spec = importlib.util.spec_from_file_location(
    "stamp_stage_contract_revision", SCRIPTS_DIR / "stamp_stage_contract_revision.py"
)
stamp = importlib.util.module_from_spec(stamp_spec)
stamp_spec.loader.exec_module(stamp)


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

    def use_real_stage_contract_and_manifest(self) -> None:
        """RF-005 remediation: copy the ACTUAL shipped STAGE_CONTRACT.yaml, manifest.yaml, and
        every real template byte-for-byte from this repository, instead of re-typing a
        synthetic subset in test code. This is what lets AllStageCoverageTests exercise the
        real, current contract for all 9 stages rather than a hand-maintained duplicate that
        could silently drift from what actually ships. Paired SKILL.md files are deliberately
        not stubbed here: generate_prompt.py never requires them to exist for eligibility —
        only for (non-blocking) drift detection, which this test class does not exercise."""
        real_plugin_root = (
            REAL_ROOT / "tooling" / "claude-marketplace" / "plugins" / "negotiation-ai-sdlc"
        )
        shutil.copy(
            real_plugin_root / "references" / "STAGE_CONTRACT.yaml",
            self.plugin_root / "references" / "STAGE_CONTRACT.yaml",
        )
        shutil.copy(
            real_plugin_root / "prompt-library" / "sdlc" / "manifest.yaml",
            self.plugin_root / "prompt-library" / "sdlc" / "manifest.yaml",
        )
        for template_path in (real_plugin_root / "prompt-library" / "sdlc").glob("*.md"):
            shutil.copy(
                template_path, self.plugin_root / "prompt-library" / "sdlc" / template_path.name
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


def write_gate_artifact(fake: "FakeRootBuilder", change_id: str, filename: str, field: str, value: str) -> Path:
    """RF-005: write the minimal artifact generate_prompt.py itself needs to evaluate one
    required_artifacts gate check — just the one named field, nothing else. generate_prompt.py's
    own frontmatter read (vc.parse_frontmatter) never requires an `artifact:`/heading-shaped
    body like validate_change.py's stricter CLI validator does, so this stays deliberately
    minimal rather than duplicating that unrelated contract."""
    d = fake.change_dir(change_id)
    path = d / filename
    path.write_text(f"---\n{field}: {value}\n---\n\n# stub\n", encoding="utf-8")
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


class GateValueMatchingTests(unittest.TestCase):
    """RF-001 remediation regression coverage. Deliberately exercises the generic
    accepted_values()/normalize_value() mechanism via the existing create-spec stage's
    required_artifacts entry (widened, for this test class only, to a synthetic two-value
    list) rather than building out review-change/release stage fixtures — that full-stage
    coverage gap is RF-005, explicitly out of scope for this remediation. The production
    STAGE_CONTRACT.yaml values (verification.md:result and review.md:gate_recommendation) use
    the same mechanism; this proves the mechanism itself is correct and generic."""

    def test_accepted_values_splits_and_normalizes(self) -> None:
        self.assertEqual(
            gp.accepted_values("pass|pass_with_limitations"), ("pass", "pass_with_limitations")
        )
        self.assertEqual(
            gp.accepted_values("PASS|Pass_With_Limitations"), ("pass", "pass_with_limitations")
        )
        self.assertEqual(gp.accepted_values("approve"), ("approve",))

    def test_normalize_value_case_insensitive(self) -> None:
        self.assertEqual(gp.normalize_value("PASS"), "pass")
        self.assertEqual(gp.normalize_value("  Pass_With_Limitations  "), "pass_with_limitations")

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fake = FakeRootBuilder(self.root)
        contract_text = STAGE_CONTRACT_TEMPLATE.format(
            ci_hash="", cs_hash="", cp_hash="", vc_hash="", fb_hash=""
        )
        contract_text = contract_text.replace(
            "required_artifacts: [intent.md:status:accepted]",
            "required_artifacts: [intent.md:status:accepted|amended]",
        )
        (self.fake.plugin_root / "references" / "STAGE_CONTRACT.yaml").write_text(
            contract_text, encoding="utf-8"
        )
        self.fake.write_manifest()
        self.fake.write_all_templates()
        self.fake.write_repo_config()

    def test_generation_accepts_any_explicitly_listed_value(self) -> None:
        self.fake.write_artifact(
            "20260101-fixture", "intent.md", artifact="intent", status="amended",
            extra='accepted_by: "Tester"\naccepted_at: "2026-01-01"',
        )
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 0, err)

    def test_generation_accepts_case_insensitive_match(self) -> None:
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="ACCEPTED")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 0, err)

    def test_generation_refuses_value_outside_list(self) -> None:
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="draft")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("required gate not passed", err)
        self.assertIn("need one of", err)


class PathContainmentTests(unittest.TestCase):
    """RF-003 remediation regression coverage."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fake = FakeRootBuilder(self.root)
        self.fake.write_stage_contract()
        self.fake.write_manifest()
        self.fake.write_all_templates()
        self.fake.write_repo_config()

    def test_refuse_template_path_traversal_absolute(self) -> None:
        outside = Path(self.tmp.name).parent / "secret_template.md"
        outside.write_text("SECRET CONTENT SHOULD NEVER APPEAR", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        bad_manifest = MANIFEST_TEMPLATE.replace(
            "    template: capture-intent.md\n", f"    template: {outside}\n"
        )
        (self.fake.plugin_root / "prompt-library" / "sdlc" / "manifest.yaml").write_text(
            bad_manifest, encoding="utf-8"
        )
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 1)
        self.assertIn("escapes its authorized root", err)

    def test_refuse_template_path_traversal_dotdot(self) -> None:
        bad_manifest = MANIFEST_TEMPLATE.replace(
            "    template: capture-intent.md\n", "    template: ../../../../etc/passwd\n"
        )
        (self.fake.plugin_root / "prompt-library" / "sdlc" / "manifest.yaml").write_text(
            bad_manifest, encoding="utf-8"
        )
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 1)
        self.assertIn("escapes its authorized root", err)

    def test_refuse_required_artifact_path_traversal(self) -> None:
        bad_contract = STAGE_CONTRACT_TEMPLATE.format(
            ci_hash="", cs_hash="", cp_hash="", vc_hash="", fb_hash=""
        )
        bad_contract = bad_contract.replace(
            "required_artifacts: [intent.md:status:accepted]",
            "required_artifacts: [../../../../etc/passwd:status:accepted]",
        )
        (self.fake.plugin_root / "references" / "STAGE_CONTRACT.yaml").write_text(
            bad_contract, encoding="utf-8"
        )
        self.fake.change_dir("20260101-fixture")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 1)
        self.assertIn("escapes its authorized root", err)

    def test_refuse_template_symlink_escape(self) -> None:
        outside = Path(self.tmp.name).parent / "secret_template_for_symlink.md"
        outside.write_text("SECRET", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        link_path = self.fake.plugin_root / "prompt-library" / "sdlc" / "escape-link.md"
        try:
            link_path.symlink_to(outside)
        except OSError:
            self.skipTest("symlinks not supported in this environment")
        self.addCleanup(lambda: link_path.unlink(missing_ok=True))
        bad_manifest = MANIFEST_TEMPLATE.replace(
            "    template: capture-intent.md\n", "    template: escape-link.md\n"
        )
        (self.fake.plugin_root / "prompt-library" / "sdlc" / "manifest.yaml").write_text(
            bad_manifest, encoding="utf-8"
        )
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 1)
        self.assertIn("escapes its authorized root", err)

    def test_valid_template_and_artifact_paths_still_accepted(self) -> None:
        self.fake.write_artifact("20260101-fixture", "intent.md", artifact="intent", status="accepted")
        code, out, err = generate(self.root, "20260101-fixture", "create-spec")
        self.assertEqual(code, 0, err)


class StageIdentifierTests(unittest.TestCase):
    """RF-004 remediation regression coverage."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fake = FakeRootBuilder(self.root)
        self.fake.write_stage_contract()
        self.fake.write_manifest()
        self.fake.write_all_templates()
        self.fake.write_repo_config()

    def test_refuse_path_like_stage_traversal(self) -> None:
        self.fake.change_dir("20260101-fixture")
        code, out, err = generate(self.root, "20260101-fixture", "../../etc/passwd")
        self.assertEqual(code, 1)
        self.assertIn("not a valid stage identifier", err)

    def test_refuse_path_like_stage_with_slash(self) -> None:
        self.fake.change_dir("20260101-fixture")
        code, out, err = generate(self.root, "20260101-fixture", "foo/bar")
        self.assertEqual(code, 1)
        self.assertIn("not a valid stage identifier", err)

    def test_refuse_unknown_but_well_formed_stage_still_refused_by_contract(self) -> None:
        # Well-formed per STAGE_ID_RE but not a real Stage Contract entry -- must still be
        # refused by the pre-existing dict-membership check, not silently accepted.
        self.fake.change_dir("20260101-fixture")
        code, out, err = generate(self.root, "20260101-fixture", "not-a-real-stage")
        self.assertEqual(code, 1)
        self.assertIn("no Stage Contract entry", err)

    def test_valid_canonical_stage_still_accepted(self) -> None:
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)


class StampScriptTests(unittest.TestCase):
    """RF-002 remediation regression coverage for stamp_stage_contract_revision.py."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _run_stamp(self, root: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "stamp_stage_contract_revision.py"), str(root)],
            capture_output=True, text=True,
        )

    def test_stamps_correct_hash_after_clean_commit(self) -> None:
        fake = FakeRootBuilder(self.root, as_git_repo=True)
        fake.write_stage_contract()
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "add stage contract")
        sc_hash = fake.commit_hash_for(
            Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/STAGE_CONTRACT.yaml")
        )
        result = self._run_stamp(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        for stage in ("capture-intent", "create-spec", "create-plan", "verify-change", "fix-diagnosed-bug"):
            content = (fake.plugin_root / "prompt-library" / "sdlc" / f"{stage}.md").read_text(encoding="utf-8")
            self.assertIn(f'stage_contract_revision: "{sc_hash}"', content)

    def test_idempotent_second_run_reports_no_changes(self) -> None:
        fake = FakeRootBuilder(self.root, as_git_repo=True)
        fake.write_stage_contract()
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "add stage contract")
        first = self._run_stamp(self.root)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self._run_stamp(self.root)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("No changes needed", second.stdout)

    def test_refuses_on_dirty_stage_contract(self) -> None:
        fake = FakeRootBuilder(self.root, as_git_repo=True)
        fake.write_stage_contract()
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "add stage contract")
        contract_path = fake.plugin_root / "references" / "STAGE_CONTRACT.yaml"
        contract_path.write_text(
            contract_path.read_text(encoding="utf-8") + "\n# dirty edit\n", encoding="utf-8"
        )
        result = self._run_stamp(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("uncommitted changes", result.stderr)

    def test_refuses_without_git_history(self) -> None:
        fake = FakeRootBuilder(self.root, as_git_repo=False)
        fake.write_stage_contract()
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        result = self._run_stamp(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("REFUSED", result.stderr)

    def test_end_to_end_stamp_then_generate_reports_no_drift(self) -> None:
        fake = FakeRootBuilder(self.root, as_git_repo=True)
        skill_hash = fake.commit_hash_for(
            Path("tooling/claude-marketplace/plugins/negotiation-ai-sdlc/skills/capture-intent/SKILL.md")
        )
        fake.write_stage_contract(ci_hash=skill_hash)
        fake.write_manifest()
        fake.write_all_templates()
        fake.write_repo_config()
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "stage contract with real skill hash")
        result = self._run_stamp(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", "stamp templates")
        code, out, err = generate(self.root, "20269999-brand-new", "capture-intent")
        self.assertEqual(code, 0, err)
        content = Path(out.strip()).read_text(encoding="utf-8")
        self.assertIn("drift_warning: false", content)
        self.assertIn("drift_details: []", content)


class AllStageCoverageTests(unittest.TestCase):
    """RF-005 remediation regression coverage.

    Exercises the REAL, shipped STAGE_CONTRACT.yaml/manifest.yaml/templates (copied
    byte-for-byte via FakeRootBuilder.use_real_stage_contract_and_manifest, not re-typed here)
    for every one of the 9 canonical stages, so a future change to any stage's real
    required_artifacts/context_class is exercised by this suite rather than only by a separate,
    hand-maintained synthetic fixture like the one GenerationTests/DriftTests use.

    EXPECTED_REQUIREMENTS/EXPECTED_CONTEXT_CLASS below are this test's own independent,
    hardcoded semantic expectation of what each stage's gate should require. This is what
    lets the suite catch an incorrect required status/value in the real file: every gated
    stage is also tested with SENTINEL — a value that must never be accepted — and the real
    file's accepted-value set is asserted to equal exactly what this test expects, not merely
    assumed from whatever the file currently says. If someone weakens or removes a gate check
    in STAGE_CONTRACT.yaml, either the structural assertion or the SENTINEL refusal fails.
    """

    EXPECTED_CONTEXT_CLASS: dict[str, str] = {
        "capture-intent": "none",
        "create-spec": "repository_evidence",
        "create-plan": "repository_evidence",
        "implement-change": "repository_evidence",
        "diagnose-bug": "repository_evidence",
        "fix-diagnosed-bug": "repository_evidence",
        "verify-change": "repository_evidence",
        "review-change": "repository_evidence",
        "release": "none",
    }

    # stage -> [(artifact_path, field, (accepted_value, ...)), ...]
    EXPECTED_REQUIREMENTS: dict[str, list[tuple[str, str, tuple[str, ...]]]] = {
        "capture-intent": [],
        "create-spec": [("intent.md", "status", ("accepted",))],
        "create-plan": [
            ("intent.md", "status", ("accepted",)),
            ("spec.md", "status", ("accepted",)),
        ],
        "implement-change": [("plan.md", "status", ("accepted",))],
        "diagnose-bug": [],
        "fix-diagnosed-bug": [("debug-evidence.md", "fix_authorized", ("true",))],
        "verify-change": [("plan.md", "status", ("accepted",))],
        "review-change": [("verification.md", "result", ("pass", "pass_with_limitations"))],
        "release": [("review.md", "gate_recommendation", ("approve", "conditional_approval"))],
    }

    SENTINEL = "definitely_not_an_accepted_value"

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fake = FakeRootBuilder(self.root)
        self.fake.use_real_stage_contract_and_manifest()
        self.fake.write_repo_config()

        vc_spec = importlib.util.spec_from_file_location(
            "vc_coverage", self.root / "sdlc" / "scripts" / "validate_change.py"
        )
        vc = importlib.util.module_from_spec(vc_spec)
        vc_spec.loader.exec_module(vc)
        contract_text = (
            self.fake.plugin_root / "references" / "STAGE_CONTRACT.yaml"
        ).read_text(encoding="utf-8")
        self.real_stages = gp.parse_stage_yaml(contract_text, vc.parse_simple_scalar)["stages"]

    def test_stage_set_matches_expectation(self) -> None:
        # Canary: a 10th real stage (or a renamed/removed one) must fail this test loudly,
        # not be silently skipped by the data-driven loops below.
        self.assertEqual(set(self.real_stages.keys()), set(self.EXPECTED_REQUIREMENTS.keys()))
        self.assertEqual(len(self.EXPECTED_REQUIREMENTS), 9)

    def _assert_real_matches_expected(self, stage: str) -> list[tuple[str, str, tuple[str, ...]]]:
        expected_reqs = self.EXPECTED_REQUIREMENTS[stage]
        real_entry = self.real_stages[stage]
        self.assertEqual(
            self.EXPECTED_CONTEXT_CLASS[stage], real_entry["context_class"],
            f"{stage}: context_class drifted from expectation",
        )
        real_reqs = [gp.split_triple(e, stage) for e in real_entry["required_artifacts"]]
        self.assertEqual(
            len(real_reqs), len(expected_reqs),
            f"{stage}: number of required_artifacts entries drifted from expectation",
        )
        for (rp, rf, rv), (ep, ef, ev) in zip(real_reqs, expected_reqs):
            self.assertEqual((rp, rf), (ep, ef), f"{stage}: required artifact/field drifted")
            self.assertEqual(
                set(gp.accepted_values(rv)), set(ev),
                f"{stage}: accepted-value set for {rp}:{rf} drifted from expectation",
            )
        return expected_reqs

    def test_all_nine_stages_generate_successfully(self) -> None:
        for stage in self.EXPECTED_REQUIREMENTS:
            with self.subTest(stage=stage):
                expected_reqs = self._assert_real_matches_expected(stage)
                change_id = f"20269000-cov-{stage.replace('-', '')}"
                if stage != "capture-intent":
                    self.fake.change_dir(change_id)

                written: list[tuple[Path, str]] = []
                for path, field, accepted in expected_reqs:
                    artifact_path = write_gate_artifact(self.fake, change_id, path, field, accepted[0])
                    written.append((artifact_path, artifact_path.read_text(encoding="utf-8")))

                code, out, err = generate(self.root, change_id, stage)
                self.assertEqual(code, 0, err)
                content = Path(out.strip()).read_text(encoding="utf-8")

                # Correct template selected + correct provenance stage/template values.
                self.assertIn(f'stage: "{stage}"', content)
                self.assertIn(f'template_id: "{stage}"', content)
                self.assertIn("template_revision:", content)

                # Output is DERIVED / NON-CANONICAL.
                self.assertIn("DERIVED / NON-CANONICAL", content)

                # Correct required-artifact/gate checks applied — reflected in provenance.
                if expected_reqs:
                    for path, _field, _accepted in expected_reqs:
                        self.assertIn(f"`{path}`", content)
                else:
                    self.assertIn("None required for this stage.", content)

                # No canonical artifact modified.
                for artifact_path, before in written:
                    self.assertEqual(before, artifact_path.read_text(encoding="utf-8"))

                print(f"[stage-coverage] {stage}: generate OK, gate={expected_reqs or 'none'}")

    def test_sentinel_value_refused_for_every_gated_requirement(self) -> None:
        for stage, expected_reqs in self.EXPECTED_REQUIREMENTS.items():
            if not expected_reqs:
                continue
            for sentinel_index in range(len(expected_reqs)):
                with self.subTest(stage=stage, requirement_index=sentinel_index):
                    change_id = f"20269000-neg-{stage.replace('-', '')}-{sentinel_index}"
                    self.fake.change_dir(change_id)
                    for i, (path, field, accepted) in enumerate(expected_reqs):
                        value = self.SENTINEL if i == sentinel_index else accepted[0]
                        write_gate_artifact(self.fake, change_id, path, field, value)
                    code, out, err = generate(self.root, change_id, stage)
                    self.assertEqual(code, 1)
                    self.assertIn("required gate not passed", err)
                    self.assertIn(expected_reqs[sentinel_index][0], err)

    # --- explicit special-state coverage (also reachable via the data-driven loops above,
    # named individually per the review requirement that these exact cases be visible) ---

    def test_capture_intent_new_case_succeeds_without_existing_directory(self) -> None:
        change_id = "20269000-new-capture-intent"
        self.assertFalse((self.root / "sdlc" / "changes" / change_id).exists())
        code, out, err = generate(self.root, change_id, "capture-intent")
        self.assertEqual(code, 0, err)

    def test_review_change_accepts_pass(self) -> None:
        change_id = "20269000-review-pass"
        write_gate_artifact(self.fake, change_id, "verification.md", "result", "pass")
        code, out, err = generate(self.root, change_id, "review-change")
        self.assertEqual(code, 0, err)

    def test_review_change_accepts_pass_with_limitations(self) -> None:
        change_id = "20269000-review-pwl"
        write_gate_artifact(self.fake, change_id, "verification.md", "result", "pass_with_limitations")
        code, out, err = generate(self.root, change_id, "review-change")
        self.assertEqual(code, 0, err)

    def test_release_accepts_approve(self) -> None:
        change_id = "20269000-release-approve"
        write_gate_artifact(self.fake, change_id, "review.md", "gate_recommendation", "approve")
        code, out, err = generate(self.root, change_id, "release")
        self.assertEqual(code, 0, err)

    def test_release_accepts_conditional_approval(self) -> None:
        change_id = "20269000-release-conditional"
        write_gate_artifact(self.fake, change_id, "review.md", "gate_recommendation", "conditional_approval")
        code, out, err = generate(self.root, change_id, "release")
        self.assertEqual(code, 0, err)

    def test_release_refuses_non_eligible_review_state(self) -> None:
        change_id = "20269000-release-reject"
        write_gate_artifact(self.fake, change_id, "review.md", "gate_recommendation", "reject")
        code, out, err = generate(self.root, change_id, "release")
        self.assertEqual(code, 1)
        self.assertIn("required gate not passed", err)

    def test_diagnose_bug_and_fix_diagnosed_bug_have_distinct_prerequisites(self) -> None:
        # diagnose-bug: required_artifacts is empty -- only needs the change dir to exist
        # (context_class: repository_evidence needs .sdlc/config.local.yaml, already present).
        diag_id = "20269000-diagnose-only"
        self.fake.change_dir(diag_id)
        code, out, err = generate(self.root, diag_id, "diagnose-bug")
        self.assertEqual(code, 0, err)

        # fix-diagnosed-bug: requires debug-evidence.md:fix_authorized:true specifically --
        # a bare existing change dir (diagnose-bug's whole prerequisite) is NOT sufficient.
        fix_id = "20269000-fix-needs-evidence"
        self.fake.change_dir(fix_id)
        code, out, err = generate(self.root, fix_id, "fix-diagnosed-bug")
        self.assertEqual(code, 1)
        self.assertIn("does not exist for this change", err)

        write_gate_artifact(self.fake, fix_id, "debug-evidence.md", "fix_authorized", "true")
        code, out, err = generate(self.root, fix_id, "fix-diagnosed-bug")
        self.assertEqual(code, 0, err)


if __name__ == "__main__":
    unittest.main()
