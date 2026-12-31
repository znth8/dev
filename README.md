# ZENITH DEV — Engine Development Lab

DEV is the public, repository-local engineering lane for evaluating technologies and preparing reviewable software-engineering candidates for the owning repository.

## Implemented in this public edition

- A versioned candidate-record contract in contracts/engine-candidate.v1.schema.json.
- A dependency-free local validator for source identity, license-review metadata, test/security/compatibility status, sensitive-field names, credential-like strings, and evidence field bounds.
- A read-only GitHub Actions validation workflow that compiles the validator, validates the synthetic example, and runs unit tests.
- On `main` only, CI emits a small sanitized `execution_evidence` JSON artifact with commit/run provenance and a seven-day retention period for explicit KIT archive-only intake. No source code, secrets, private data, or remote execution is included.
- Candidate records remain metadata for review. The validator does not fetch or build a candidate's source, run tests on external code, authenticate an Owner, or authorize integration.

## Quick start

Requirements: Python 3.11 or newer.

Validate the supplied synthetic example:

~~~bash
python tools/validate_candidate.py examples/candidate.example.json
~~~

Run the unit tests and compile check:

~~~bash
python -m unittest discover -s tests -v
python -m compileall -q tools tests
~~~

Create a candidate record from the example only after replacing its synthetic source reference with a source you have reviewed. Do not include credentials, private repository details, private source, or confidential data. The validator rejects secret-like fields and credential patterns. It rejects a public accepted_by_owner status because this repository cannot authenticate private Owner approval.

## Execution and compute boundary

- DEV runs only DEV-owned workflows on DEV's own GitHub Actions runners or explicitly authorized local development environments.
- DEV does not build, test, repair, or check out other repositories as dispatched jobs.
- No remote task intake, cross-repository dispatch, shared worker pool, private credentials, paid GPU activation, or production deployment is enabled.
- A candidate patch is delivered as reviewable source/evidence; the owning repository independently reviews and tests it.

## Safety and release

- Public visibility is not a license. Verify third-party code, model, dataset, and asset rights before reuse.
- Do not put private Zenith architecture, repository inventories, credentials, private source, or confidential data here.
- A passing candidate-metadata validation is not an implementation test, security audit, owner approval, or production release.

## Status

Candidate metadata validation and its repository-local CI are implemented and tested. Main-branch validation evidence is emitted as a short-lived Actions artifact; KIT retrieval remains a separate manual, archive-only operation. Broader DEV engineering tools—such as dependency/license research, compatibility testing, benchmark execution, and reproducible prototype/build environments—are not yet implemented in this public repository.
