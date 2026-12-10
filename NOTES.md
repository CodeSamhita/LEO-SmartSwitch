# NOTES

## Overview
LEO Smart Home: an ESP32 hub (S3) serves a web app on home WiFi (`leohub.local`, currently `192.168.1.115`). It talks to
edge devices over signed ESP-NOW: a 4-relay smart switch (C3) and a water-tank monitor (C3).
Versions in the code and on the devices: hub **2.11.0**, switch **2.12.0**, tank **1.13.1**.

## How to run
- **Build:** `arduino-cli` 1.5.1 is at `C:\Users\balak\arduino-cli-leo\`. Always pass
  `--config-file C:\Users\balak\arduino-cli-leo\arduino-cli.yaml`.
  It has esp32 core 3.3.12, ArduinoJson 7.4.3, NeoPixel 1.15.5, Async TCP 3.6.0 and ESP Async WebServer 3.12.1.
- **Board settings:** the FQBNs are in `docs/firmware.md`. Built files go to `C:\Users\balak\arduino-cli-leo\build-hub`.
- **Hub update over WiFi:** from the build folder, run `curl -F "fw=@LEO_Hub.ino.bin" http://192.168.1.115/api/ota`.
  Use a relative path, since `/c/...` paths fail. It needs no login only while no hub password is set.
- **Check versions:** `curl http://192.168.1.115/api/state`.
- **Web UI preview:** `.claude/launch.json` has `leo-webui-mock`, which runs `tools/mock_hub.py`. It serves `INDEX_HTML` from the `.ino`
  with a fake hub state, and `/mocklog` lists the commands the page sent.

## Structure
- `LEO_Hub/LEO_Hub.ino`: the hub, with the web app built in. The UI is the `INDEX_HTML` string, and the API is under `/api/*`.
- `LEO_SwitchEdge/`, `LEO_TankEdge/`: the edge sketches.
- `docs/`: setup, architecture, hardware, web app, firmware, protocol, security, troubleshooting.
- `CHAT_HANDOFF.md`: the full chat from the 2026-11-13 session.
- `CHAT_LOG.md`: the running chat log. User messages are word for word, and each reply is summarised.
- `designs/themes.html`: theme mock-ups of the Home screen. It's a design preview only, not used by the hub.
- `tools/mock_hub.py`: the mock hub for previewing the web UI.

## Restore point
- **Code:** the git tag `restore-2026-11-29`.
- **Chat backup:** the raw transcript, the export zip, a copy of Claude's memory and step-by-step `RESTORE.md`
  are in `D:\USER\Documents\LEO-SmartSwitch-restore\2026-11-29\`. That folder is outside the repo because it holds private data.

## Decisions
- **Theme (2.11.0):** stored in the browser's localStorage (`leoTheme`, `leoAcc`), not on the hub, so each phone can
  have its own look. All UI colours go through CSS variables; `html[data-theme=light]` overrides them.
- **Home master toggle:** uses the existing `C_ALL` (cmd 2). The hub already handles night lock, Activity logging
  and skipping relays not in use, so only the UI changed.
- **Separate arduino-cli setup:** it has its own config and folders, so the old IDE 1.x data (esp32 core 2.0.17) in
  `D:\USER\Documents\ArduinoData` stays untouched.

## Known issues / TODO
- **Theme designs waiting for the user's pick:** `designs/themes.html` (Neon and Aqua from the old designs, plus Dark and
  Light). Build the chosen one(s) into the hub only after the user picks.
- Tap the master toggle on the real hub to confirm it works there.
- The offline alert is not yet tested on the real hub. Schedules, away mode, eco mode and the high-power alert are.
- The docs may not cover the master toggle, the port-8080 tank view or LED calibration.
- No hub password is set yet. The web app warns about it.
- **Ideas from the user's old designs** (`D:\USER\Downloads\leo-dashboard.html`, `leo_tank_monitor_ui_preview.html`),
  none built yet:
  - weekly schedules with repeat days
  - morning, away and eco modes
  - rooms with icons
  - summary tiles on Home (switches on, power now, today's cost)
  - a monthly energy view
  - alerts for high power or a device going offline
  - a WiFi scan list
  - time zone and energy-rate settings in the UI
  - config export / backup
  - tank: today's min / max / avg and a richer status (sensor health, buzzer reason, uptime)

## Log
- 2026-11-13: README version table fixed. Added the master on/off toggle to the Home Smart Switch card (hub 2.9.1).
  Installed arduino-cli and the esp32 3.3.12 toolchain. Built the hub and flashed it over WiFi; the live hub runs 2.9.1.
- 2026-11-29: Wrote `CHAT_HANDOFF.md` (full chat for a new session) and created `NOTES.md`. Moved the mock hub into
  `tools/`. Backed up the chat outside the repo, then committed and tagged `restore-2026-11-29`
  and pushed both to GitHub.
- 2026-12-02: Started `CHAT_LOG.md`. Compared the user's two old UI designs with the current app and listed the
  missing ideas under Known issues / TODO.
- 2026-12-02: Built the design-idea features into hub 2.10.0 (Smart tab and the rest).
- 2026-12-03: Previewed 2.10.0 on the mock (the mock now blocks the jump to leohub.local). Every new screen works.
  Fixed the empty Time card. Not flashed to the real hub or committed yet.
- 2026-12-03: Flashed hub 2.10.0 over WiFi; it's live. The Smart Switch was already offline (last heard 07:58).
- 2026-12-03: Committed hub 2.10.0 as `99bbce8` and pushed it to GitHub.
- 2026-12-03: Checked the boards: the tank is on 1.13.1 and the switch code is still 2.12.0, both latest; nothing to flash. The switch is still offline.
- 2026-12-04: The Smart Switch is back online (2.12.0). Tested a schedule on the real hub: the LED Bulb went ON at 3:47 and
  OFF at 3:48, on time and logged. Removed the test schedules afterwards.
- 2026-12-04: Added a theme option (Dark / Light / Auto, six accent colours) in a Look card on the Hub page; hub 2.11.0.
  Checked on the mock, then flashed; it's live.
- 2026-12-09: Tested on the real hub: eco (off after 1 min), away (on in the window, off at its end) and the
  high-power alert (fires after 10 s, clears) all work. Smart settings were reset to empty afterwards.
- 2026-12-10: The user said the theme didn't match their old designs. Made `designs/themes.html` with Neon and Aqua
  looks taken from them. No hub change yet; waiting for the user's pick.
