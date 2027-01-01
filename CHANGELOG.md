# Changelog

## 2.1

- Settings, channel details, analytics and saved briefs are now encrypted with Windows DPAPI. An existing database is encrypted at first launch. Earlier builds cannot open it afterwards.
- **Disconnect & erase** now also revokes the app's Google access.
- The optional coach refuses Ollama cloud models, including local aliases of them.
- OAuth client files and saved settings are validated. Google requests ignore `.netrc` and CA-bundle environment overrides and do not follow redirects.
- Updated Pillow to 13.0.0 for security fixes.

## 2.0

- Added 1-hour, 6-hour and 24-hour checkpoints for new public uploads, with late checks labeled separately.
- Added comparisons with similar-length uploads, report export and video-specific AI questions.
- Added same-channel reconnection, protected backups and merge-based restore.
- Added a per-user Windows installer and desktop reminders for completed reviews.

## 1.x

- Introduced the Windows dashboard, daily briefs, video rankings, background monitoring and optional Ollama coach.
- Added light and dark themes, high-DPI rendering and keyboard navigation.
