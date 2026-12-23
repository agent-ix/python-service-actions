---
id: FR-002
title: Opt-in evidence recording in the library CI workflow
type: FR
---

# Opt-in evidence recording in the library CI workflow

## Description

The shared library CI workflow SHALL record the test run as bound evidence only
when its caller asks for it.

## Behavior

The workflow `lib-ci.yml` SHALL accept a boolean input `record_evidence`, off by
default, and a string input `evidence_suite`, the suite id to record under.
Without `record_evidence` the workflow SHALL run the same pytest command as
before, with no trace emission, no `junit.xml`, no quoin install and no record
step. Callers of this workflow use it at `@main`, so this is what every present
caller gets.

With `record_evidence` the workflow SHALL remove any existing `junit.xml`, run
pytest with `QUIRE_TRACE_EMIT=1` and `--junit-xml=junit.xml`, install a pinned
`@agent-ix/quoin` from the public npm registry, and run
`quoin evidence record --suite <evidence_suite> --tool "pytest <version>" --adapter junit --results junit.xml`.
The record step SHALL run after a failed test run, and the job SHALL still end
as failed, and likewise when the record step fails. Because the runner is
discarded, the job also uploads the records quoin writes as a workflow
artifact. No token or secret is used for any of this.

The caller supplies the `ix-trace-py` dependency,
`junit_family = "xunit1"` in its pytest configuration, and the suite registry
`spec/evidence/suites.md` declaring the suite. The contract for that repository
is [ix-trace-py FR-003](ix://agent-ix/ix-trace-py/FR-003).

## Acceptance Criteria

| ID | Criteria | Verification |
|----|----------|--------------|
| FR-002-AC-1 | With `record_evidence` absent the pytest step runs exactly `poetry run pytest --json-report --json-report-file=pytest.json` with trace emission unset, and no step added for recording runs. | Test |
| FR-002-AC-2 | With `record_evidence` the pytest step removes the old `junit.xml` and runs pytest with `QUIRE_TRACE_EMIT=1` and `--junit-xml=junit.xml`. | Test |
| FR-002-AC-3 | With `record_evidence` the record step runs `quoin evidence record` with the caller's suite, the version of the pytest that ran and the junit adapter, after a passing or a failing test run, and the job fails when the tests or the record fail. | Test |
| FR-002-AC-4 | The quoin install is pinned to one exact version from the public npm registry and uses no token or secret. | Inspection |

## Dependencies

- **Upstream**: [ix-trace-py FR-003](ix://agent-ix/ix-trace-py/FR-003).
- **Downstream**: library repositories that call `lib-ci.yml`.
