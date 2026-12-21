# Data handling and security

## Report a concern

Contact the repository owner privately. Include the affected version, what you observed and reproduction steps using fictional data. Keep tokens, OAuth files, channel reports and unredacted screenshots out of issues and commits.

## Access and storage

- The app requests YouTube read-only and Analytics read-only scopes. Google sign-in opens in your browser and uses a loopback callback.
- Windows DPAPI protects credentials, first-day records and backup files. Other records in the local SQLite database and exported text and CSV files can be readable. Protect your Windows account and exports.
- One channel is supported per Windows profile. Use **Reconnect** to renew access. **Disconnect & erase** clears the local app history and automatic backup. It does not delete your external exports. Revoke consent separately through [Google Account connections](https://myaccount.google.com/connections).
- The optional coach sends the chosen report and question to Ollama on the same computer. Use a downloaded local model if that information must stay on the device.
- The Windows builds are unsigned. Review the source and build locally if you need to verify the build process.

## Before sharing a change

Inspect the staged file list. Never include client credentials, database files, backups, build output or logs. Use only demo screenshots. If a secret has been shared, revoke or rotate it with the provider.
