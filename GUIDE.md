# Tube Pilot 2 for Windows

A local desktop dashboard and morning briefing for one YouTube channel per Windows account. MIT licensed application code. No hosted backend. No OpenAI key. The included sample is fictional.

Use Light or Dark in the sidebar. The choice is saved locally and also applies to daily reminders. Windows controls native file and sign-in dialogs.

![Light theme](preview.png)
![Dark theme](dark.png)

Upgrading from Tube Pilot 1 or ChannelScope? Disable background monitoring in the old app before switching, close it, then enable it in Tube Pilot if desired. Both use the same local profile and startup entry so existing data stays available. Do not disconnect just to upgrade.

## First 24 hours

![First day demo](first-day.png)

- Run Tube-Pilot-Setup.exe to install for the current Windows user under LocalAppData / Programs / Tube Pilot, or run the portable Tube Pilot.exe. Setup uses Windows PowerShell to create shortcuts. Close the previous app and stop its background monitor before updating. Save the background setting again in version 2. To remove the app, disable monitoring, close it, then remove the executable and shortcuts. Disconnect only if you intend to clear local data.
- Use Settings → Reconnect to renew a login for the same channel. If the previous client is unavailable, choose Use new OAuth file. A different channel is rejected before stored credentials are replaced.
- Use Sync now after publishing or choose a 15-minute interval for prompt discovery. The app checks the most recent 50 uploads and continues following known pending IDs. Tracking is for new public, non-live uploads. An upload first discovered more than 24 hours and 15 minutes after publication has no reliable initial reading and is skipped. Existing private/unlisted views can affect cumulative counts after a visibility change.
- After discovery the app schedules 1h, 6h and 24h checks using the YouTube publication timestamp. It requires Windows awake and signed in with internet and a running monitor or open app. Captures show actual ages. More than 15 minutes late excludes the 24h reading from comparisons. Missing earlier readings stay missed. Counts are platform snapshots, subject to reporting delays and corrections.
- A review compares up to ten earlier on-time uploads from the retained history. At least three known durations between half and twice the current length, on the same side of the three-minute boundary, are required. This heuristic does not identify Shorts or match topics. Rates use available counts and at least 100 views per qualifying upload. The threshold in Settings determines when changes warrant attention. No thumbnail or CTR diagnosis is inferred from views alone.
- For videos at least 40 seconds long, a delayed retention check may add the watch ratio near 30 seconds from the Pacific dates overlapping the first day. This is extra context. See [YouTube dimensions](https://developers.google.com/youtube/analytics/dimensions) and [video data](https://developers.google.com/youtube/v3/docs/videos). It is not an exact 24-hour retention measurement.
- Backups use Windows DPAPI and omit login credentials. One rolling daily-backup.tpb is written at the first successful sync of the local day. Settings → Backup creates a separate encrypted copy. Restore merges recent history and reports for the same channel and Windows profile on this computer. Disconnect also deletes the automatic copy. Text and CSV exports are plain files. Store them privately.
- Visit First 24 hours to select a video, export the report or ask the optional local coach. The desktop reminder is controlled by the report notification checkbox. If both reports are ready together, the video reminder takes priority. The app is not a hosted monitoring service.

## Desktop navigation

Select a metric card to switch the trend chart. The 7d, 14d and 28d controls change the chart period. The summary cards and top video ranking always cover the latest week. Hover over a chart for the exact date and value.

Use Ctrl+1 through Ctrl+6 for the original six pages and Ctrl+7 for First 24 hours. Select a video row to see its complete title and figures. Select a column heading to sort before exporting. The coach suggestions fill the question box so you can edit the question before sending it to local Ollama.

## Pehli baar ka setup

1. Tube Pilot.exe ko apne PC ki permanent location se open karein. Pehle sample data nazar aayega.
2. [Google Cloud Console](https://console.cloud.google.com/) mein apna project banayein. YouTube Data API v3 aur YouTube Analytics API enable karein.
3. Google Auth Platform mein Branding aur Audience configure karein. External Testing mein channel owner ki email ko Test users mein add karein. Data Access mein youtube.readonly aur yt-analytics.readonly select karein.
4. Clients mein Desktop app OAuth client banayein. Download ki hui JSON ko apne private folder mein rakhein. App mein Connect channel dabayein aur JSON select karein. Browser mein apna sahi YouTube channel choose karein. Sign-in ke baad app par wapas aayein. Google login ke liye 3 minutes milte hain.
5. Activity mein snapshot dekhein. Settings mein monitoring ka interval, report ka local hour, change threshold aur language choose karein. Run in background tick karke Save settings karein. Worker ka heartbeat Activity mein check karein.
6. Daily brief mein latest analysis aur saved reports milengi. Agar abhi rows available nahi hain to baad mein Sync now try karein. Testing mode mein Google ko dobara consent chahiye ho sakta hai.

## How it works

- Overview compares the latest reported seven calendar days with the preceding week. Missing rows are omitted. No percent comparison appears for incomplete weeks or nonpositive baselines. Hover over chart points for values. The chart joins available dates.
- Activity takes channel snapshots every 60 minutes by default. Subscriber totals may be rounded or hidden. Day-level Analytics are refreshed every six hours, on manual sync and when a report is due. Detailed daily data can lag behind the current date. Dates marked PT follow YouTube reporting days.
- At or after 09:00 local time, a successful sync saves one brief for the local date with the newest available Analytics day. Later data can update that brief. A 45-second reminder appears on first creation if enabled. Missed time while offline is not reconstructed. See Daily brief for history.
- Comparisons use the previous seven calendar days. Recommendations are rule-based experiments, not causal findings. Differences in video length and format matter. Videos ranks up to ten items by views. CSV and text exports are user-controlled.
- Optional AI coach sends the daily brief or the chosen first-day report including titles and your question to Ollama on 127.0.0.1:11434. Install [Ollama](https://ollama.com/download/windows) separately, run `ollama pull qwen2.5:1.5b` and use a downloaded local model. Ollama cloud models are refused. Check model answers against actual figures. The dashboard and reports work without Ollama.
- Monitoring requires the PC awake, online and signed in. The app checks while open. Opt-in background monitoring adds ChannelScopeMonitor under HKCU Software\Microsoft\Windows\CurrentVersion\Run and starts a separate process. Disable it before moving the executable. Allow for a running request to finish. There is no cloud service or phone delivery.

## Privacy and release notes

Each person uses their own Google Cloud desktop client and Windows account. Read-only access. No video edits, public posts or remote telemetry. Authentication uses OAuth in the system browser and a loopback callback. Windows DPAPI encrypts the records in %LOCALAPPDATA%\ChannelScope and backup files. Snapshot times, lifetime view counts and subscriber totals stay unencrypted. Version 2.1 encrypts an existing database at first launch, and earlier builds cannot open it afterwards. Protect your Windows account and exports. Successful syncs prune history and briefs older than about 29 days. When offline, saved data remains until sync or removal.

Settings → Disconnect & erase revokes the app's Google access and removes its stored channel, credentials, preferences and history. Exported files and the original client JSON are separate. If you are offline, local data is still erased and the app asks you to revoke consent at [Google Account connections](https://myaccount.google.com/connections). Disconnect before switching channels. Do not share a Windows login for separate channels.

Publish the source ZIP contents, never a configured database or Google credentials. The Windows executable is unsigned. Review dependency redistribution licenses before distributing binary builds. Review [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies) and [OAuth requirements](https://developers.google.com/identity/protocols/oauth2/production-readiness/overview) before offering a shared OAuth client. This project does not supply a verified public client.

## Run from source or build

Use Windows x64 and Python 3.13 with Tcl/Tk. In Command Prompt in this folder:

```bat
py -3.13 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements-build.txt
python -m unittest -v
python app.py
```

Close the app and run `build.bat` in the same activated terminal for a standalone dist\Tube Pilot.exe. The build also creates Tube-Pilot-Setup.exe and runs temporary-profile smoke tests. For source use only, requirements.txt is sufficient. No third-party Python packages are needed to run the packaged executable.

app.py contains the Tk desktop UI. engine.py implements YouTube requests, data storage and brief generation. monitor.py controls the per-user worker. test_agent.py tests offline fixtures. Live OAuth, real channel sync and Windows sign-in startup require an actual local account test.

## Windows display support

Use Windows 10 (1703 or newer) or Windows 11. The executable declares PerMonitorV2 in app.manifest. Running from source sets DPI awareness before creating Tk windows. display.py generates the icon family and chooses separate small and large shell icons. Run `python display.py` to regenerate logo.ico and mark.png. Charts use Pillow for antialiasing. Keep the manifest, icons and display.py with the source when building.
