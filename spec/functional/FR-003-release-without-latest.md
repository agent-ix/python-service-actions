---
id: FR-003
title: Release a service image without moving latest
type: FR
---

# Release a service image without moving latest

## Description

The service CI workflow SHALL let a caller publish the image of a git tag
without moving the `latest` tag of that image.

## Behavior

A deployment that follows `latest` changes when a release moves that tag, also
when its chart does not. The workflow `ci.yml` SHALL accept a boolean input
`publish_latest`, on by default, and pass it to the `image-metadata` action,
which SHALL accept the same input. Callers use both at `@main`, so the default
keeps the tags of every present caller.

With `publish_latest` off, a git tag SHALL publish the image under its version
and its git tag only. A build that is not for a git tag never publishes `latest`.

`image-metadata` SHALL install Poetry in a virtual environment of its own under
`RUNNER_TEMP`, as `lib-ci.yml` does, because the runner image does not allow
`pipx` to write to its shared environment.

## Acceptance Criteria

| ID | Criteria | Verification |
|----|----------|--------------|
| FR-003-AC-1 | For a git tag, `image-metadata` requests `latest` when `publish_latest` is absent or `true`, and does not when it is `false`. For a branch it never does. | Test |
| FR-003-AC-2 | `ci.yml` declares `publish_latest` as a boolean that is `true` by default, and passes it to `image-metadata`. | Test |
| FR-003-AC-3 | The Poetry step of `image-metadata` creates its environment under `RUNNER_TEMP`, installs Poetry 2.3.1 there and adds it to `GITHUB_PATH`, without `pipx`. | Test |

## Dependencies

- **Upstream**: `agent-ix/docker-actions/create-metadata`, whose `is_release`
  input adds the `latest` tag.
- **Downstream**: service repositories that call `ci.yml`.
