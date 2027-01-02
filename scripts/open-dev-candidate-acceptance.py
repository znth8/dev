from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "candidate.example.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_validator(candidate: Path, expected_code: int = 0):
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "validate_candidate.py"), str(candidate)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
        timeout=30,
    )
    if result.returncode != expected_code:
        raise AssertionError(
            f"DEV validator exit mismatch: expected={expected_code} actual={result.returncode}; "
            f"stdout={result.stdout[-1000:]} stderr={result.stderr[-1000:]}"
        )
    return result


def main() -> None:
    candidate = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    assert candidate["license_review"]["status"] == "review_required"
    assert candidate["status"] == "research"
    with tempfile.TemporaryDirectory(prefix="open-dev-candidate-") as temp:
        base = Path(temp)
        good_path = base / "candidate.json"
        good_path.write_text(json.dumps(candidate, sort_keys=True, indent=2), encoding="utf-8")
        good = run_validator(good_path)
        assert good.stdout.strip() == "candidate_valid"

        rejected = {}

        owner_claim = json.loads(json.dumps(candidate))
        owner_claim["status"] = "accepted_by_owner"
        owner_path = base / "owner-claim.json"
        owner_path.write_text(json.dumps(owner_claim), encoding="utf-8")
        owner_result = run_validator(owner_path, expected_code=1)
        assert "status_invalid" in owner_result.stderr
        rejected["owner_approval_claim"] = "rejected"

        no_license_evidence = json.loads(json.dumps(candidate))
        no_license_evidence["license_review"] = {"status": "approved", "evidence": []}
        license_path = base / "license-approval.json"
        license_path.write_text(json.dumps(no_license_evidence), encoding="utf-8")
        license_result = run_validator(license_path, expected_code=1)
        assert "license_approval_requires_evidence" in license_result.stderr
        rejected["unsupported_license_approval"] = "rejected"

        secret = json.loads(json.dumps(candidate))
        secret["private_token"] = "placeholder-not-a-real-token"
        secret_path = base / "secret.json"
        secret_path.write_text(json.dumps(secret), encoding="utf-8")
        secret_result = run_validator(secret_path, expected_code=1)
        assert "sensitive_content_rejected" in secret_result.stderr
        rejected["sensitive_field"] = "rejected"

        bad_commit = json.loads(json.dumps(candidate))
        bad_commit["source"]["commit"] = "not-a-sha"
        commit_path = base / "bad-commit.json"
        commit_path.write_text(json.dumps(bad_commit), encoding="utf-8")
        commit_result = run_validator(commit_path, expected_code=1)
        assert "source_fields_invalid" in commit_result.stderr
        rejected["invalid_commit"] = "rejected"

        duplicate_path = base / "duplicate.json"
        duplicate_path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
        duplicate_result = run_validator(duplicate_path, expected_code=2)
        assert "duplicate_json_key" in duplicate_result.stderr
        rejected["duplicate_json_key"] = "rejected"

        symlink_path = base / "candidate-symlink.json"
        symlink_path.symlink_to(good_path)
        symlink_result = run_validator(symlink_path, expected_code=2)
        assert "input_must_be_regular_file" in symlink_result.stderr
        rejected["symlink_input"] = "rejected"

        evidence_dir = ROOT / "dist" / "open-dev-candidate-acceptance"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        payload_path = evidence_dir / "candidate.json"
        shutil.copy2(EXAMPLE, payload_path)
        evidence = {
            "schema_version": 1,
            "evidence_type": "open-dev-candidate-metadata-acceptance",
            "repository": os.environ.get("GITHUB_REPOSITORY", "local"),
            "commit": os.environ.get("GITHUB_SHA", "local"),
            "workflow": os.environ.get("GITHUB_WORKFLOW", "local"),
            "run_id": int(os.environ.get("GITHUB_RUN_ID", "0")),
            "candidate_id": candidate["candidate_id"],
            "candidate_status": candidate["status"],
            "license_review_status": candidate["license_review"]["status"],
            "validation": candidate["validation"],
            "accepted": "candidate_valid",
            "negative_cases": rejected,
            "external_source_checkout": False,
            "external_code_execution": False,
            "dispatch_enabled": False,
        }
        evidence_path = evidence_dir / "execution-evidence.json"
        evidence_path.write_text(
            json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        entries = []
        for path in (payload_path, evidence_path):
            data = path.read_bytes()
            entries.append({"path": path.name, "size_bytes": len(data), "sha256": sha256(data)})
        manifest = {
            "schema_version": 1,
            "artifact_type": "dev-candidate-validation-acceptance",
            "repository": os.environ.get("GITHUB_REPOSITORY", "local"),
            "commit": os.environ.get("GITHUB_SHA", "local"),
            "run_id": int(os.environ.get("GITHUB_RUN_ID", "0")),
            "files": entries,
        }
        manifest_path = evidence_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        readback = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in readback["files"]:
            data = (evidence_dir / item["path"]).read_bytes()
            assert len(data) == item["size_bytes"]
            assert sha256(data) == item["sha256"]

        print(json.dumps({
            "acceptance": "PASS",
            "candidate_id": candidate["candidate_id"],
            "candidate_status": candidate["status"],
            "license_review_status": candidate["license_review"]["status"],
            "negative_cases": rejected,
            "evidence_manifest_readback": "PASS",
        }, sort_keys=True))


if __name__ == "__main__":
    main()
