# ZENITH DEV — Engine Development Lab

DEV is the public, repository-local engineering lane for researching, prototyping, upgrading, and validating reusable engine capabilities.

## Scope
- Evaluate public technologies and dependencies for fitness, security, compatibility, and license/rights.
- Maintain reproducible prototypes, compatibility matrices, benchmarks, and test evidence.
- Produce versioned candidate patches and integration proposals for review by the owning CORE repository.
- Keep experiments isolated, bounded, and reproducible.

## Execution and compute boundary
- DEV runs only DEV-owned workflows on DEV's own GitHub Actions runners or explicitly authorized local development environments.
- DEV is not a shared compute service and does not build, test, repair, or check out other repositories as dispatched jobs.
- No remote task intake, cross-repository dispatch, shared worker pool, private credentials, paid GPU activation, or production deployment is enabled by this repository.
- A candidate patch is delivered as reviewable source/evidence; the owning repository independently reviews and tests it.

## Safety and release
- Public visibility is not a license. Do not reuse third-party code, models, datasets, or assets until their licenses and rights are verified.
- Do not put private Zenith architecture, repository inventories, credentials, private source, or confidential data here.
- No production integration or release is implied by a passing local test.
- Changes are proposed through pull requests; no automatic merge or production deployment.

## Status
Initial public repository bootstrap. Runtime, workflows, contracts, and tests are to be added on a dedicated development branch and validated before claiming operational readiness.
