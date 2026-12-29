# Compatibility Matrix — MEDIA Studio (`v1.0.0-RC1`)

> **Policy:** Only Kodi versions and platforms actually tested and verified are declared as supported.

## 1. Kodi & Platform Compatibility

| Platform / OS | Kodi Version | GUI API | Status | Verified Evidence |
| :--- | :--- | :---: | :---: | :--- |
| **Sony Bravia XR-55A80J** (Android TV 12, ARM 32-bit, OLED 4K) | **Kodi `22.0-BETA1` (Piers)** | `xbmc.gui 5.18.0` | **PASS (Verified)** | GUI `1920×1080` on `3840×2160@60 Hz` OLED; `0.92 s` cold start; `150.8–158.1 MiB` steady-state PSS; `0` non-EGL errors; 25/25 functional (`v0.9.5-beta`) + 6/6 visual polish (`v0.9.6-beta`) PASS; 4K HDR10 & Dolby Vision native playback verified. |
| **Windows 11 x64** (Portable `-p`) | **Kodi `22.0-BETA1` (Piers)** | `xbmc.gui 5.18.0` | **PASS (Verified)** | Clean install + upgrade from `v0.9.6-beta`, `0` XML errors, `0` `kodi.log` errors, full D-pad & 1080p visual QA passed. |
| **Kodi 21 (Omega) & older** | `<= 21.x` | `<= 5.17.0` | **FAIL (Not Supported)** | `addon.xml` strictly enforces `xbmc.gui 5.18.0` (Kodi 22 Piers). |
| **Linux / LibreELEC / CoreELEC** | Kodi 22 (Piers) | `xbmc.gui 5.18.0` | **NOT TESTED** | Standard `platform="all"` native XML skin; not physically verified yet. |
| **macOS / tvOS / iOS / Xbox** | Kodi 22 (Piers) | `xbmc.gui 5.18.0` | **NOT TESTED** | Standard `platform="all"` native XML skin; not physically verified yet. |

---

## 2. Optional Add-on Integrations

MEDIA Studio requires **zero external add-ons** to function completely. The following optional Kodi 22 add-ons have been verified or are supported natively:

| Add-on | Role | Dependency | Status | Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Up Next** (`service.upnext`) | Automatic next-episode prompt during credits | Optional | **PASS (Verified on Bravia)** | Tested with `service.upnext v1.5.1` on Sony Bravia XR-55A80J alongside MEDIA Studio OSD. |
| **Gismeteo Weather** (`weather.gismeteo`) | Live Home header weather & full forecast screen | Optional | **PASS (Verified on Bravia & Portable)** | Verified with Kodi 22 `Weather.Data(Current.*/Today.*/Daily.*)` + legacy fallback in `MyWeather.xml`. |
| **Subtitle services** (`service.subtitles.*`) | Subtitle search & download from OSD | Optional | **PASS (Native)** | Supported via `DialogSubtitles.xml` and redesigned `DialogSettings.xml` / `DialogSelect.xml`. |
| **Global Search** (`script.globalsearch`) | Extended library search | Optional | **PASS (Native)** | Compatible with native `DialogKeyboard.xml` and MEDIA Studio local search fallback. |
| **TMDb Helper** (`plugin.video.themoviedb.helper`) | Extended metadata / artwork | Optional | **PARTIAL (Compatible, non-mandatory)** | Supported as optional Kodi add-on; MEDIA Studio does not require it. |
| **Artwork Dump** (`script.artwork.dump`) | Local ClearLogo / artwork caching | Optional | **PASS (Native)** | ClearLogos automatically displayed in Home, Movies, TV Shows, and Details. |
