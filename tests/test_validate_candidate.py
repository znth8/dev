import tempfile
import unittest
from pathlib import Path

from tools.validate_candidate import MAX_INPUT_BYTES, _load, validate


def sample():
    return {
        "schema_version": 1,
        "candidate_id": "candidate-001",
        "target": "engine",
        "source": {"kind": "paper", "reference": "https://example.org/paper"},
        "license_review": {"status": "approved", "evidence": ["review record"]},
        "validation": {"tests": "passed", "security_review": "passed", "compatibility": "compatible"},
        "status": "candidate",
    }


class CandidateTests(unittest.TestCase):
    def test_valid_candidate(self):
        self.assertEqual(validate(sample()), [])

    def test_unknown_field_rejected(self):
        value = sample()
        value["surprise"] = True
        self.assertIn("unknown_root_fields", validate(value))

    def test_bad_commit_rejected(self):
        value = sample()
        value["source"]["commit"] = "not-a-sha"
        self.assertIn("source_fields_invalid", validate(value))

    def test_unhashable_enum_values_fail_closed(self):
        for path in ("kind", "tests", "status"):
            value = sample()
            if path == "kind":
                value["source"]["kind"] = []
            elif path == "tests":
                value["validation"]["tests"] = []
            else:
                value["status"] = []
            self.assertTrue(validate(value), path)

    def test_sensitive_field_rejected(self):
        value = sample()
        value["private_token"] = "placeholder"
        self.assertEqual(validate(value), ["sensitive_content_rejected"])

    def test_credential_pattern_in_notes_rejected(self):
        value = sample()
        value["notes"] = "token " + "ghp_" + ("A" * 24)
        self.assertEqual(validate(value), ["sensitive_content_rejected"])

    def test_approved_license_requires_evidence(self):
        value = sample()
        value["license_review"]["evidence"] = []
        self.assertIn("license_approval_requires_evidence", validate(value))

    def test_public_validator_cannot_assert_owner_acceptance(self):
        value = sample()
        value["status"] = "accepted_by_owner"
        self.assertIn("status_invalid", validate(value))

    def test_boolean_schema_version_rejected(self):
        value = sample()
        value["schema_version"] = True
        self.assertIn("schema_version_must_be_1", validate(value))

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.json"
            path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate_json_key"):
                _load(path)

    def test_symlink_input_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.json"
            link = Path(directory) / "candidate.json"
            source.write_text("{}", encoding="utf-8")
            link.symlink_to(source)
            with self.assertRaisesRegex(ValueError, "input_must_be_regular_file"):
                _load(link)

    def test_oversized_input_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.json"
            path.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "input_size_invalid"):
                _load(path)


if __name__ == "__main__":
    unittest.main()
