<div align="center">
  <img src="./mark.png" width="76" alt="Tube Pilot logo">
  <h1>Tube Pilot</h1>
  <p><strong>See how a YouTube upload performed in its first 24 hours.</strong></p>
  <p>Windows desktop · Python 3.13 · Read-only YouTube access · Optional local AI</p>
  <p><a href="https://github.com/itxjerry365/TubePilot/releases/latest/download/Tube-Pilot-Setup.exe"><strong>Download for Windows</strong></a> · <a href="#install">Install</a> · <a href="./GUIDE.md">User guide</a> · <a href="./SECURITY.md">Privacy & security</a> · <a href="./CHANGELOG.md">Changes</a></p>
</div>

![First-day video review with fictional data](first-day.png)

Tube Pilot records public video counters at 1, 6 and 24 hours after publication. It compares the first day with earlier uploads of similar length, flags changes and suggests experiments for the next video. You can review a sample channel without a Google login.

## What you can learn

| Question | Where to look |
| --- | --- |
| How did the launch go? | **First 24 hours** shows snapshot times, views, likes and comments. Late readings are labeled. |
| What changed this week? | **Overview** compares weekly totals and charts 7, 14 or 28 days. |
| What could I try next? | **Daily brief** compares the latest available day with the preceding week. Suggestions are available in Roman Urdu and English. |
| Which videos brought subscribers? | **Videos** sorts the top uploads and exports the table to CSV. |
| Can I ask about one upload? | **AI coach** sends the selected report and your question to an optional local Ollama model. |

<details>
<summary>Dashboard previews with sample data</summary>

![Light dashboard](preview.png)
![Dark dashboard](dark.png)

</details>

## Install

1. **[Download Tube-Pilot-Setup.exe](https://github.com/itxjerry365/TubePilot/releases/latest/download/Tube-Pilot-Setup.exe)** and open it. Python is not needed.
2. Windows may warn that the publisher is unknown because the installer is not code-signed. If you downloaded it from this repository, choose **More info → Run anyway**.
3. Select **Install**, then **Open Tube Pilot**.

Requires 64-bit Windows 10 (1703 or newer) or Windows 11. Every version and its SHA-256 checksum is on the [releases page](https://github.com/itxjerry365/TubePilot/releases). GitHub Actions builds each installer from this source code.

## Run from source

Use Windows x64 with Python 3.13 and Tcl/Tk. Download the source, extract it and open **Command Prompt** in the project directory.

```bat
py -3.13 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python app.py
```

## First steps

1. Explore **First 24 hours** in demo mode.
2. To connect a channel, enable YouTube Data API v3 and YouTube Analytics API in your Google Cloud project. Create a Desktop OAuth client and choose its JSON file in **Connect channel**. [Detailed setup in Roman Urdu](GUIDE.md#pehli-baar-ka-setup).
3. Select **Sync now** after publishing. In **Settings**, enable background monitoring and reminders if you want checks after closing the window.

## Reading a result

The PC must be signed in, awake and online. Tube Pilot can only record counters while it runs. A reading more than 15 minutes late is excluded from first-day comparisons. At least three prior on-time uploads of comparable duration are needed for a baseline. A fall in views alone cannot establish why it happened.

The [guide](GUIDE.md) covers timing, retention, backups, Google sign-in and optional AI. Read the [data handling notes](SECURITY.md) before connecting a channel.

## Development

With the virtual environment active, install the pinned build dependencies, run the Windows tests and build the desktop app and installer.

```bat
python -m pip install -r requirements-build.txt
python -m unittest -v
build.bat
```

The build writes `dist\Tube Pilot.exe` and `dist\Tube-Pilot-Setup.exe`. The build script runs startup checks with temporary data. Live channel access and overnight monitoring require separate testing.

| Module | Responsibility |
| --- | --- |
| `app.py`, `widgets.py`, `display.py` | Desktop screens, controls and Windows DPI handling |
| `engine.py`, `monitor.py` | YouTube requests, storage, scheduling and reminders |
| `firstday.py` | Checkpoints, comparison rules and video-specific suggestions |
| `backups.py`, `installer.py` | Protected report backups and per-user setup |

See [Contributing](CONTRIBUTING.md) for the review checklist. The application code uses the [MIT license](LICENSE).
