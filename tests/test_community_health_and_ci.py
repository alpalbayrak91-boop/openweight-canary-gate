import ast
import pathlib
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

REQUIRED_COMMUNITY_FILES = [
    "README.md",
    "LICENSE",
    "CODE_OF_CONDUCT.md",
    "CONTRIBUTING.md",
    ".github/ISSUE_TEMPLATE/bug_report.md",
    ".github/ISSUE_TEMPLATE/feature_request.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/workflows/ci.yml",
]


class TestCommunityHealthAndCI(unittest.TestCase):
    def test_01_required_community_health_and_ci_files_exist(self):
        missing = []
        for rel in REQUIRED_COMMUNITY_FILES:
            p = REPO_ROOT / rel
            if not p.is_file() or p.stat().st_size < 40:
                missing.append(rel)
        self.assertEqual(missing, [], f"Missing or empty required files: {missing}")

    def test_02_license_is_mit(self):
        text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", text)
        self.assertIn("Permission is hereby granted, free of charge", text)

    def test_03_zero_ascii_0x24_across_repo(self):
        offenders = []
        for p in sorted(REPO_ROOT.rglob("*")):
            if ".git" in p.parts or "__pycache__" in p.parts or not p.is_file():
                continue
            if 0x24 in p.read_bytes():
                offenders.append(str(p.relative_to(REPO_ROOT)))
        self.assertEqual(offenders, [], f"Found forbidden 0x24 byte in: {offenders}")

    def test_04_zero_bare_ast_assert_in_python_files(self):
        offenders = []
        for p in sorted(REPO_ROOT.rglob("*.py")):
            if ".git" in p.parts or "__pycache__" in p.parts:
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            for node in ast.walk(tree):
                if isinstance(node, ast.Assert):
                    offenders.append(f"{p.relative_to(REPO_ROOT)}:{node.lineno}")
        self.assertEqual(offenders, [], f"Bare ast.Assert stripped under -O: {offenders}")

    def test_05_core_modules_pass_under_O_and_Werror_without_warnings(self):
        for script in ("openweight_zdr_vram_router.py", "heretic_canary_and_weight_vault.py"):
            proc = subprocess.run(
                [sys.executable, "-B", "-O", "-W", "error", str(REPO_ROOT / script)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"{script} failed: {proc.stderr}")
            self.assertNotIn("ResourceWarning", proc.stderr, f"ResourceWarning in {script}: {proc.stderr}")
            self.assertNotIn("Exception ignored", proc.stderr, f"Ignored exception in {script}: {proc.stderr}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
