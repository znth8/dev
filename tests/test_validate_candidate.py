import unittest
from tools.validate_candidate import validate

def sample():
    return {"schema_version":1,"candidate_id":"candidate-001","target":"engine","source":{"kind":"paper","reference":"https://example.org/paper"},"license_review":{"status":"approved","evidence":["review record"]},"validation":{"tests":"passed","security_review":"passed","compatibility":"compatible"},"status":"accepted_by_owner"}

class CandidateTests(unittest.TestCase):
    def test_valid_candidate(self): self.assertEqual(validate(sample()), [])
    def test_owner_acceptance_without_checks_rejected(self):
        value=sample(); value["license_review"]["status"]="review_required"
        self.assertIn("owner_acceptance_requires_license_security_tests_and_compatibility", validate(value))
    def test_unknown_field_rejected(self):
        value=sample(); value["surprise"]=True
        self.assertIn("unknown_root_fields", validate(value))
    def test_bad_commit_rejected(self):
        value=sample(); value["source"]["commit"]="not-a-sha"
        self.assertIn("source_fields_invalid", validate(value))

if __name__ == "__main__": unittest.main()
