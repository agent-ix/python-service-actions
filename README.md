# Reusable Docker GitHub Workflows

[![Discord](https://img.shields.io/badge/Discord-Join%20us-5865F2?logo=discord&logoColor=white)](https://discord.gg/k8DVhuYBR2)

This repo contains reusable workflows for:
- Building Docker images with PBR versioning
- Running pytest, black, and flake8 with summary + artifact output
- Layer caching with GHCR
- Tarball-based image transfer for parallel runners

## Library CI and evidence recording

`lib-ci.yml` runs pytest, black and ruff for a library. With `record_evidence: true`
it also records the pytest run with quoin and uploads the records. It is off by
default.

```yaml
jobs:
  ci:
    uses: agent-ix/python-service-actions/.github/workflows/lib-ci.yml@main
    with:
      record_evidence: true
```

The caller needs `ix-trace-py` as a dependency, `junit_family = "xunit1"` in its
pytest configuration, and a suite registry at `spec/evidence/suites.md`.
`evidence_suite` names the suite, `SUITE-001` by default.

## Usage Example

```yaml
jobs:
  ci:
    uses: agent-ix/python-service-actions/.github/workflows/build.yml@main
    with:
      image: ghcr.io/${{ github.repository }}
    secrets:
      REGISTRY_USER: ${{ github.actor }}
      REGISTRY_PASSWORD: ${{ secrets.GITHUB_TOKEN }}
```