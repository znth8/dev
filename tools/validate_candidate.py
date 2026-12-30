"""Strict, dependency-free validator for DEV engine-candidate records."""
import json
import re
import sys
from pathlib import Path

KINDS = {"upstream_release", "git_commit", "paper", "benchmark", "internal_prototype"}
LICENSE = {"not_started", "review_required", "approved", "rejected"}
TESTS = {"not_run", "failed", "passed"}
COMPAT = {"unknown", "incompatible", "compatible"}
STATUSES = {"research", "prototype", "candidate", "rejected", "accepted_by_owner"}
HEX = re.compile(r"^[0-9a-f]{7,64}$")

def validate(data):
    errors = []
    if not isinstance(data, dict):
        return ["root_must_be_object"]
    required = {"schema_version", "candidate_id", "target", "source", "license_review", "validation", "status"}
    if set(data) - required - {"notes"}: errors.append("unknown_root_fields")
    if required - set(data): errors.append("missing_root_fields")
    if data.get("schema_version") != 1: errors.append("schema_version_must_be_1")
    if not isinstance(data.get("candidate_id"), str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", data.get("candidate_id", "")): errors.append("candidate_id_invalid")
    if not isinstance(data.get("target"), str) or not data.get("target") or len(data.get("target", "")) > 100: errors.append("target_invalid")
    src = data.get("source")
    if not isinstance(src, dict) or set(src) - {"kind","reference","commit"} or not {"kind","reference"} <= set(src): errors.append("source_invalid")
    elif src["kind"] not in KINDS or not isinstance(src["reference"], str) or not src["reference"] or ("commit" in src and (not isinstance(src["commit"], str) or not HEX.fullmatch(src["commit"]))): errors.append("source_fields_invalid")
    lic = data.get("license_review")
    if not isinstance(lic, dict) or set(lic) != {"status","evidence"}: errors.append("license_review_invalid")
    elif lic["status"] not in LICENSE or not isinstance(lic["evidence"], list) or len(lic["evidence"]) > 20 or any(not isinstance(x, str) for x in lic["evidence"]): errors.append("license_review_fields_invalid")
    val = data.get("validation")
    if not isinstance(val, dict) or set(val) != {"tests","security_review","compatibility"}: errors.append("validation_invalid")
    elif val["tests"] not in TESTS or val["security_review"] not in TESTS or val["compatibility"] not in COMPAT: errors.append("validation_fields_invalid")
    if data.get("status") not in STATUSES: errors.append("status_invalid")
    if data.get("status") == "accepted_by_owner" and (not isinstance(lic, dict) or lic.get("status") != "approved" or not isinstance(val, dict) or val.get("tests") != "passed" or val.get("security_review") != "passed" or val.get("compatibility") != "compatible"):
        errors.append("owner_acceptance_requires_license_security_tests_and_compatibility")
    if "notes" in data and (not isinstance(data["notes"], str) or len(data["notes"]) > 4000): errors.append("notes_invalid")
    return errors

def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python tools/validate_candidate.py PATH", file=sys.stderr); return 2
    try:
        data = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"input_error: {exc}", file=sys.stderr); return 2
    errors = validate(data)
    if errors:
        print("\n".join(errors), file=sys.stderr); return 1
    print("candidate_valid")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
