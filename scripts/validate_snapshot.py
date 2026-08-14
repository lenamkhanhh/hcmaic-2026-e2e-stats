"""Validate the sanitized public HCMAIC evidence bundle."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
TEXT_TARGETS = [ROOT / "README.md", ROOT / "docs", ROOT / "data"]

ALLOWED_QUALITY_TOKENS = {
    "OFFICIAL",
    "OFFICIAL_FORMULA_REPLICA",
    "ENGINEERING_PROXY",
    "UNVALIDATED",
    "EXPLORATORY_SMALL_N",
}

FORBIDDEN_PATTERNS = {
    "windows_user_path": re.compile(r"[A-Za-z]:\\(?:Users|Code|Kaggle)\\", re.I),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    "huggingface_token": re.compile(r"hf_[A-Za-z0-9]{20,}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def load_json(path: Path) -> object:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def iter_public_text() -> list[tuple[Path, str]]:
    files: list[Path] = []
    for target in TEXT_TARGETS:
        if target.is_file():
            files.append(target)
        elif target.is_dir():
            files.extend(path for path in target.rglob("*") if path.is_file())
    return [(path, path.read_text(encoding="utf-8")) for path in files]


def main() -> None:
    json_paths = sorted(DATA_DIR.glob("*.json"))
    if not json_paths:
        raise SystemExit("No JSON snapshot files found.")

    payloads = {path.name: load_json(path) for path in json_paths}
    registry = payloads["artifact_registry.json"]
    assert isinstance(registry, dict)
    artifacts = registry.get("artifacts")
    assert isinstance(artifacts, list) and artifacts
    for artifact in artifacts:
        assert artifact["binary_in_public_repo"] is False
        sha = artifact.get("sha256")
        if sha is not None:
            assert re.fullmatch(r"[0-9a-f]{64}", sha), artifact["id"]

    snapshot = payloads["e2e_snapshot.json"]
    assert isinstance(snapshot, dict)
    assert snapshot["overall_status"] == "NOT_FULL_E2E_COMPLETE"

    findings: list[str] = []
    for path, text in iter_public_text():
        for name, pattern in FORBIDDEN_PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{path.relative_to(ROOT)}: {name}")
    if findings:
        raise SystemExit("Public safety scan failed:\n" + "\n".join(findings))

    combined = "\n".join(text for _, text in iter_public_text())
    missing = sorted(token for token in ALLOWED_QUALITY_TOKENS if token not in combined)
    if missing:
        raise SystemExit(f"Status vocabulary missing from bundle: {missing}")

    print(f"PASS: {len(json_paths)} JSON files; {len(artifacts)} artifact records")


if __name__ == "__main__":
    main()
