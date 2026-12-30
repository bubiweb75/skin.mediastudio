# Compatibility Matrix — MEDIA Studio (`v1.1.0-beta.10` / `1.1.0~beta10`)

> **Policy:** Only Kodi versions and platforms physically tested and verified are declared as supported. Community compatibility reports on untested platforms are warmly welcome via [Compatibility Report](https://github.com/bubiweb75/skin.mediastudio/issues/new?template=compatibility_report.md).

## 1. Kodi & Platform Compatibility

| Platform / OS | Kodi Version | GUI API | Status | Test-Device Measurements / Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Android TV 12 (4K OLED TV, ARM 32-bit)** | **Kodi `22.0-BETA1` (Piers)** | `xbmc.gui 5.18.0` | **Verified (PASS)** | Test device: Sony Bravia XR-55A80J (`1920×1080` GUI optimized for 4K TV with native `3840×2160` 4K HDR10 & Dolby Vision playback). Measured on test device: **`171.2 MiB` PSS**, **`1.61 s` cold start**, `0` skin/Python errors; artwork sampling suspends while video playback is active. |
| **Windows 11 x64** | **Kodi `22.0-BETA1` (Piers)** | `xbmc.gui 5.18.0` | **Verified (PASS)** | `1920×1080` GUI: clean install, upgrade from `v1.0.0`, rollback to `v1.0.0` with settings preserved, full D-pad & visual QA, `0` `kodi.log` errors, `kodi-addon-checker --branch=piers` `0` errors / `0` warnings. |
| **Kodi 21 (Omega) & older** | `<= 21.x` | `<= 5.17.0` | **Not Supported** | `addon.xml` strictly requires `xbmc.gui 5.18.0` (Kodi 22 Piers). |
| **Linux / LibreELEC / CoreELEC** | Kodi 22 (Piers) | `xbmc.gui 5.18.0` | **Not Yet Tested** | Standard `platform="all"` native XML + stdlib Python skin; testers welcome! |
| **NVIDIA Shield TV / Google TV / Android TV 13–14** | Kodi 22 (Piers) | `xbmc.gui 5.18.0` | **Not Yet Tested** | Expected compatible; testers welcome! |
| **macOS / tvOS / iOS / Xbox** | Kodi 22 (Piers) | `xbmc.gui 5.18.0` | **Not Yet Tested** | Standard `platform="all"` native XML skin; testers welcome! |

---

## 2. Current Feature Scope (`v1.1.0-beta.10`)

| Kodi Area | Status in `v1.1.0-beta.10` |
| :--- | :--- |
| **Movies, TV Shows, Seasons, Episodes, Collections** | **Complete & Verified** |
| **Home, Sidebar, Continue Watching, Favorites, Search** | **Complete & Verified** |
| **Player OSD, Timeline Seek, Chapters, Audio/Video/Subtitle Dialogs** | **Complete & Verified** |
| **Settings, Skin Settings, Theme Engine, Add-on Browser, Weather** | **Complete & Verified** |
| **Music, Photos, Live TV (PVR), Radio, Games** | **In Development (`MS-13.6+`, hidden until complete)** |

---

## 3. Optional Add-on Integrations

MEDIA Studio requires **zero external add-ons** to function completely. Verified optional integrations:

| Add-on | Role | Dependency | Status |
| :--- | :--- | :---: | :---: |
| **Up Next** (`service.upnext`) | Next-episode prompt during credits | Optional | **Verified (Android TV)** |
| **Weather add-ons** (e.g. `weather.gismeteo`) | Header weather & full forecast screen | Optional | **Verified (Android TV & Windows)** |
| **Subtitle services** (`service.subtitles.*`) | Subtitle search & download from OSD | Optional | **Supported (Native)** |
| **Global Search** (`script.globalsearch`) | Extended library search | Optional | **Supported (Native)** |
| **Artwork Dump** (`script.artwork.dump`) | Local ClearLogo & artwork caching | Optional | **Supported (Native)** |
| **TMDb Helper** (`plugin.video.themoviedb.helper`) | Extended metadata / artwork | Optional | **Compatible (Non-mandatory)** |
