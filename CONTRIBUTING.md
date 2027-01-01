# Contributing to Tube Pilot

Use a short-lived branch and keep each pull request focused on one change. Follow the Windows setup in [README.md](README.md).

## Review checklist

- Explain the user-facing behavior, the reason for the change and how to test it.
- Run `python -m unittest -v` in the project environment. Add a regression test for changed behavior.
- Use temporary profiles and mocked API responses. Keep real channel data out of test fixtures.
- For desktop changes, check light and dark themes at 150% scaling and at minimum window size.
- For checkpoint changes, test late readings, missing counts, duplicate syncs and insufficient comparison history.
- Document new dependencies and any changes to data storage, network access or Google scopes.

Keep release binaries separate from source commits. To publish a version, update `CHANGELOG.md` and `.github/release-notes.md`, then push a tag such as `v2.1.0`. The release workflow tests, builds and publishes the installer. Read [SECURITY.md](SECURITY.md) before reporting sensitive issues.
