# Saitenwerk – Codex working guide

This file supplements the repository-level project documentation. The canonical
Saitenwerk development rules are in:

- `.agents/skills/Saitenwerk---Die-native-Android-Gitarrenlern-App/SKILL.md`

## Before editing

1. Confirm the branch, commit SHA, and actual tracked source tree.
2. Read `README.md`, `SAITENWERK_PROJEKTSTATUS.md`, the current build workflow,
   and the latest successful build metadata.
3. Verify where the current workflow obtains the Android source. Do not assume
   that a documented directory exists in the checkout.
4. Identify existing tests and validation scripts before adding new ones.

## Project constraints

- Native Android application; Kotlin; package `de.saitenwerk.app`.
- Preserve existing architecture and central chord/audio/data sources.
- Treat audio playback, Songbook import, navigation, persistence, and update
  flows as regression-sensitive.
- Keep `CHANGELOG.md` and the in-app changelog synchronized.
- Never put credentials, signing keys, OAuth tokens, or private MCP settings
  into the repository.

## Verification

Run the repository's actual validation and GitHub Actions workflow. Inspect
logs and artifacts. A successful CI build is not proof of correct playback or
UI behavior on a physical Android device; report device tests separately.

## Agent roles

- Explorer: read-only evidence gathering.
- Reviewer: read-only correctness/security/regression review.
- Docs researcher: primary-source API and platform verification.

Do not merge PRs or publish releases without the appropriate explicit approval.
