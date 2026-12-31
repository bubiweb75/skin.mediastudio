<p align="center">
  <img src="skin.mediastudio/media/brand/sidebar_logo.png" alt="MEDIA Studio Satin Silver Logo" width="128" />
</p>

<h1 align="center">MEDIA Studio</h1>
<p align="center">
  <strong>A Cinematic Pure Black OLED &amp; OLED Glass Skin for Kodi 22 ("Piers")</strong><br />
  <code>1920×1080</code> GUI optimized for 4K OLED TVs, with native 4K HDR10 / Dolby Vision video playback and effortless D-pad remote control.
</p>

<p align="center">
  <a href="https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.0.0">Stable v1.0.0</a> ·
  <a href="https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.1.0-beta.11">Public Beta v1.1.0-beta.11</a> ·
  <a href="INSTALLATION.md">Installation &amp; Rollback</a> ·
  <a href="COMPATIBILITY.md">Compatibility</a> ·
  <a href="KNOWN-ISSUES.md">Known Issues</a>
</p>

---

> **Current Focus (v1.1.0 Public Beta):** MEDIA Studio is currently focused on a complete, cinema-grade **Movies & TV Shows** experience (including Collections, Seasons, Episodes, Continue Watching, Search, Favorites, Weather, Add-on Manager, and Player OSD). Additional Kodi sections (**Music, Photos, Live TV / PVR, Radio, and Games**) are planned for the next phase (`MS-13.6+`) and remain intentionally hidden until completed to the same visual standard.

---

## Screenshots (1920×1080)

| Home · Satin Silver & Transparent Cinematic Sidebar | Movies · Cinematic View & Technical Badges |
| :---: | :---: |
| ![Home](skin.mediastudio/resources/screenshots/screenshot-01.jpg) | ![Movies Cinematic](skin.mediastudio/resources/screenshots/screenshot-02.jpg) |

| Movies Grid · Non-Destructive Jump Bar (`A–Z` / `Year` / `Decades`) | TV Shows · Cinematic View & Progress System |
| :---: | :---: |
| ![Movies Grid & Jump Bar](skin.mediastudio/resources/screenshots/screenshot-03.jpg) | ![TV Shows Cinematic](skin.mediastudio/resources/screenshots/screenshot-04.jpg) |

---

## Key Features

- **Fullscreen Cinematic Fanart & Larger ClearLogos:** Full-bleed `1920×1080` fanart behind posters with gradual bottom transition, `+35%` enlarged ClearLogos with automatic text fallback, transparent unfocused header controls (`A–Z` / `Year` and `Options`), and crisp clock-grade text, logo, and icon shadows.
- **3 Sidebar Modes:** **Cinematic** (transparent, full-bleed fanart behind the menu — default), **OLED Glass**, and **Pure Black**, with customizable section order and visibility.
- **Context-Aware Dynamic Bias Light:** Seamless edge-to-edge bottom ambient wash sampled strictly from active media fanart with area-dominant hue extraction (pure-Python stdlib JPEG/PNG fallback — zero external dependencies). Automatically disabled in Settings, Add-on Manager, system windows, empty states, and during video playback, and anchored to the `1920×1080` viewport when expanding the sidebar.
- **Cinematic Motion Engine & Performance Profiles:** 3 motion levels (`Off` / `Standard` / `Cinematic`), 3 speed presets (`Fast` / `Normal` / `Slow`), `Reduce Motion`, and 3 performance profiles (**Light** / **Balanced** / **Cinematic** — 100% free & open source).
- **Complete English & Italian Localization:** 100% localized UI (`en_gb` / `it_it`, `465`/`465` strings) with instant live language switching and zero skin reinstall required.
- **Customizable Home Widgets (8 Rows + `plugin://` Support):** Open **Settings → MEDIA Studio Settings → Home & Widgets → Customize Home** to toggle visibility, reorder, rename, switch between `Poster 2:3` and `Landscape 16:9`, and pick from 12 built-in library sources or enter any custom **`plugin://` add-on path or `.xsp` smart playlist**.
- **Shared Kodi Settings Isolation:** MEDIA Studio never modifies global Kodi settings automatically on install or activation. Only two standard Kodi settings can be changed upon explicit user action: `lookandfeel.skincolors` (when selecting a theme in Theme Engine) and `myvideos.selectaction` / `myvideos.playaction` (only after an explicit confirmation dialog in **Playback & OSD**).
- **Theme Engine:** 8 curated palettes (`Royal Blue`, `Ice Blue`, `Emerald`, `Crimson`, `Amber`, `Purple`, `Titanium`, `Pure White`) + custom `#RRGGBB` HEX accent with live preview.
- **Smart Non-Destructive Jump Bar:** Direct D-pad access (`Right` in Grid & List including incomplete last rows, `Down` in Cinematic View, plus Header button). Respects current `Title` / `Year` / `Decades` (`1940`, `1960`, …) and `Ascending` / `Descending` order without altering incompatible sorts unless explicitly chosen.
- **Complete Movies, TV Shows & Collections Experience:** 3 Movie/TV views (Grid, Cinematic, List), 4 Episode views (16:9 Landscape Grid, Cinematic, Split List, Episode Timeline), Spoiler Guard, ClearLogo quality verdict with automatic text fallback, clean empty states, and native Movie Sets (**Collections**).
- **Apple TV-Style HDR / Dolby Vision-Safe Player OSD:** `1920×1080` crisp GUI overlay over native 4K HDR10 / Dolby Vision video playback, thin rounded timeline with full D-pad seek (`Up` → `Left`/`Right` → `OK`/`Back`), rapid chapter stepping, normalized audio/video badges, and OLED Glass Audio/Video/Subtitle drawers.
- **100% Standalone & Add-on Friendly:** Zero mandatory external add-ons; verified optional support for Kodi 22 Weather (`weather.gismeteo`) and **Up Next** (`service.upnext`).

---

## Installation

### Stable Channel (`v1.0.0` — Automatic Updates via Repository)
1. In Kodi 22, open **Settings → File Manager → Add source** and add:
   `https://bubiweb75.github.io/repository.mediastudio/`
2. Enable **Unknown sources** in **Settings → System → Add-ons**.
3. Open **Add-ons → Install from zip file** → install `repository.mediastudio-1.0.0.zip`.
4. Open **Install from repository → MEDIA Studio Repository → Look and feel → Skin → MEDIA Studio → Install**.

> Stable repository users will **never** receive automatic beta updates; `repository.mediastudio` continues serving `v1.0.0` until `v1.1.0` is declared stable.

### Public Beta Channel (`v1.1.0-beta.11` / `1.1.0~beta11` — Opt-In ZIP)
1. Download `skin.mediastudio-1.1.0~beta11.zip` (and optional `.sha256`) from the [v1.1.0-beta.11 Pre-release](https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.1.0-beta.11).
2. In Kodi 22, open **Add-ons → Install from zip file** and select `skin.mediastudio-1.1.0~beta11.zip`.
3. Confirm switching to **MEDIA Studio**. Existing `v1.0.0` or `beta.10` skin settings are preserved automatically.
4. **Upgrading to future stable `v1.1.0`:** Version `1.1.0~beta11` uses official Kodi prerelease ordering (`1.0.0 < 1.1.0~beta10 < 1.1.0~beta11 < 1.1.0`). If you also have `repository.mediastudio` installed with automatic updates enabled in Kodi, Kodi will offer the automatic upgrade once final stable `v1.1.0` is published; ZIP-only testers can simply install the future `v1.1.0` release ZIP manually.

### Returning to Stable (`v1.0.0`)
1. Switch temporarily to **Estuary** (**Settings → Interface → Skin**).
2. Reinstall `skin.mediastudio-1.0.0.zip` from **Install from repository → MEDIA Studio Repository** (or download `v1.0.0` ZIP from [Releases](https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.0.0)).
3. Switch back to **MEDIA Studio**. Your customizations in `userdata/addon_data/skin.mediastudio/settings.xml` remain preserved.

---

## Compatibility Summary

- **Verified on Test Devices:**
  - **Sony Bravia XR-55A80J** (Android TV 12, ARM 32-bit, Kodi `22.0-BETA1`, `1920×1080` GUI optimized for 4K OLED with native 4K HDR10 & Dolby Vision playback): measured **`166.8 MiB` PSS** (compared with `171.2 MiB` on `beta.10`), **`1.50 s` cold start**, `0` skin/Python errors on our test device.
  - **Windows 11 x64** (`Kodi 22.0-BETA1`, `1920×1080` GUI): clean install, upgrade from `v1.0.0`, rollback to `v1.0.0`, `0` log errors.
- **Not Yet Tested (Community Testers Welcome!):** Linux, LibreELEC, CoreELEC, NVIDIA Shield TV, macOS, tvOS, iOS, Xbox.
- **Not Supported:** Kodi 21 (Omega) and older (`xbmc.gui 5.18.0` is required).

See [COMPATIBILITY.md](COMPATIBILITY.md) and [KNOWN-ISSUES.md](KNOWN-ISSUES.md) for full details.

---

## Public Roadmap
- **v1.0.0 (Released):** Core Pure Black OLED Movies & TV Shows foundation, Theme Engine, Player OSD, Repository auto-updates.
- **v1.1.0 Public Beta (Current — `1.1.0~beta11`):** Complete IT/EN localization, fullscreen cinematic fanart, enlarged ClearLogos, cinematic shadows, transparent header controls, context-aware Dynamic Bias Light, `Cinematic` profile rename, custom `plugin://` widget support, explicit consent for shared Kodi playback settings, and seamless sidebar expansion.
- **v1.1.0 Final / MS-13.6+ (Next):** Full Kodi sections (Music, Photos, Live TV / PVR, Radio, Games), companion helper add-on separation, and official Team Kodi repository submission readiness.

---

## Community & Support
Join the discussion, share screenshots, or follow beta progress on the official Kodi Community Forum:
- **Official Kodi Forum Thread (WIP / Public Beta):** [MEDIA Studio — A Cinematic OLED Skin for Kodi 22](https://forum.kodi.tv/showthread.php?tid=390544)

Found a bug, tested MEDIA Studio on a new device, or have a suggestion? Please open an issue using our structured templates:
- [Report a Bug](https://github.com/bubiweb75/skin.mediastudio/issues/new?template=bug_report.md)
- [Submit a Compatibility Report](https://github.com/bubiweb75/skin.mediastudio/issues/new?template=compatibility_report.md)
- [Request a Feature](https://github.com/bubiweb75/skin.mediastudio/issues/new?template=feature_request.md)

---

## License & Documentation
Licensed under **[GPL-2.0-or-later](LICENSE)**. Icons: **Phosphor Icons** (MIT). Fonts: **Plus Jakarta Sans** & **Noto Sans / Noto Mono** (SIL OFL 1.1).  
Full docs: [Installation](INSTALLATION.md) · [User Guide](USER-GUIDE.md) · [Compatibility](COMPATIBILITY.md) · [Known Issues](KNOWN-ISSUES.md) · [Changelog](CHANGELOG.md) · [Credits](CREDITS.md) · [Third-Party Notices](THIRD-PARTY-NOTICES.md) · [Attributions](ATTRIBUTIONS.md) · [Security](SECURITY.md)
