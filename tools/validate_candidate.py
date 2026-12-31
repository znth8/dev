"""Strict, dependency-free validator for DEV engine-candidate records."""
import json
import re
import stat
import sys
from pathlib import Path

KINDS = {"upstream_release", "git_commit", "paper", "benchmark", "internal_prototype"}
LICENSE = {"not_started", "review_required", "approved", "rejected"}
TESTS = {"not_run", "failed", "passed"}
COMPAT = {"unknown", "incompatible", "compatible"}
STATUSES = {"research", "prototype", "candidate", "rejected"}
HEX = re.compile(r"^[0-9a-f]{7,64}$")
SENSITIVE_KEY = re.compile(r"(token|secret|password|credential|private.?key|authorization|cookie)", re.I)
SECRET_PATTERNS = (
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"\b(?:gh[pousr]_|github_pat_|AIza)[A-Za-z0-9_-]{16,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\bBearer\s+\S{16,}",
    r"(?i)(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*[^\s]{8,}",
)
MAX_INPUT_BYTES = 1_048_576


def _contains_sensitive(value):
    if isinstance(value, dict):
        return any(SENSITIVE_KEY.search(str(key)) or _contains_sensitive(child) for key, child in value.items())
    if isinstance(value, list):
        return any(_contains_sensitive(child) for child in value)
    if isinstance(value, str):
        return any(re.search(pattern, value, re.I) for pattern in SECRET_PATTERNS)
    return False


def validate(data):
    if _contains_sensitive(data):
        return ["sensitive_content_rejected"]
    if not isinstance(data, dict):
        return ["root_must_be_object"]

    errors = []
    required = {"schema_version", "candidate_id", "target", "source", "license_review", "validation", "status"}
    if set(data) - required - {"notes"}:
        errors.append("unknown_root_fields")
    if required - set(data):
        errors.append("missing_root_fields")
    if type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
        errors.append("schema_version_must_be_1")
    candidate_id = data.get("candidate_id")
    if not isinstance(candidate_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", candidate_id):
        errors.append("candidate_id_invalid")
    target = data.get("target")
    if not isinstance(target, str) or not target.strip() or len(target) > 100:
        errors.append("target_invalid")

    src = data.get("source")
    if not isinstance(src, dict) or set(src) - {"kind", "reference", "commit"} or not {"kind", "reference"} <= set(src):
        errors.append("source_invalid")
    elif (
        not isinstance(src["kind"], str)
        or src["kind"] not in KINDS
        or not isinstance(src["reference"], str)
        or not src["reference"]
        or len(src["reference"]) > 2048
        or ("commit" in src and (not isinstance(src["commit"], str) or not HEX.fullmatch(src["commit"])))
    ):
        errors.append("source_fields_invalid")

    lic = data.get("license_review")
    if not isinstance(lic, dict) or set(lic) != {"status", "evidence"}:
        errors.append("license_review_invalid")
    elif (
        not isinstance(lic["status"], str)
        or lic["status"] not in LICENSE
        or not isinstance(lic["evidence"], list)
        or len(lic["evidence"]) > 20
        or any(not isinstance(item, str) or len(item) > 2048 for item in lic["evidence"])
    ):
        errors.append("license_review_fields_invalid")
    elif lic["status"] == "approved" and not lic["evidence"]:
        errors.append("license_approval_requires_evidence")

    val = data.get("validation")
    if not isinstance(val, dict) or set(val) != {"tests", "security_review", "compatibility"}:
        errors.append("validation_invalid")
    elif (
        not isinstance(val["tests"], str) or val["tests"] not in TESTS
        or not isinstance(val["security_review"], str) or val["security_review"] not in TESTS
        or not isinstance(val["compatibility"], str) or val["compatibility"] not in COMPAT
    ):
        errors.append("validation_fields_invalid")

    status = data.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        errors.append("status_invalid")
    if "notes" in data and (not isinstance(data["notes"], str) or len(data["notes"]) > 4000):
        errors.append("notes_invalid")
    return errors


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _load(path):
    candidate_path = Path(path)
    try:
        info = candidate_path.lstat()
    except OSError as exc:
        raise ValueError("input_unavailable") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise ValueError("input_must_be_regular_file")
    if info.st_size < 1 or info.st_size > MAX_INPUT_BYTES:
        raise ValueError("input_size_invalid")
    try:
        with candidate_path.open("r", encoding="utf-8") as handle:
            return json.load(handle, object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("input_json_invalid") from exc


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python tools/validate_candidate.py PATH", file=sys.stderr)
        return 2
    try:
        data = _load(args[0])
    except ValueError as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("candidate_valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
