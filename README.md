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
  <a href="https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.1.0-beta.12">Public Beta v1.1.0-beta.12</a> ·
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
- **Complete English & Italian Localization:** 100% localized UI (`en_gb` / `it_it`, `545`/`545` strings) with instant live language switching and zero skin reinstall required.
- **Visual Widget Source Picker & Customizable Home (8 Rows + `plugin://` Support):** Open **Settings → MEDIA Studio Settings → Home & Widgets → Customize Home** to browse 8 categories (local library, playlists, favorites, and enabled video add-ons with async preview), toggle visibility, reorder, rename, switch between `Poster 2:3`, `Landscape 16:9`, and `Square 1:1`, configure max items & sorting (`Original (add-on)` default), and use readable breadcrumbs (with advanced manual `plugin://` / `.xsp` entry preserved).
- **Shared Kodi Settings Isolation:** MEDIA Studio never modifies global Kodi settings automatically on install or activation. Only two standard Kodi settings can be changed upon explicit user action: `lookandfeel.skincolors` (when selecting a theme in Theme Engine / Visual Color Picker) and `myvideos.selectaction` / `myvideos.playaction` (only after an explicit confirmation dialog in **Playback & OSD**).
- **Visual HSL Color Picker & Theme Engine:** 8 curated palettes (`Royal Blue`, `Ice Blue`, `Emerald`, `Crimson`, `Amber`, `Purple`, `Titanium`, `Pure White`) + visual HSL Color Picker (native D-pad & mouse sliders, live Focus Ring / Button / Progress preview, automatic WCAG contrast check, zero reload until Apply) with unified active-theme toggle switches.
- **Redesigned OLED Glass Context Menu:** Micro-radius floating OLED Glass panel with item artwork/Phosphor fallback, title, year/duration, watch status, pure white focus with dark ink text, and 100% native Kodi & add-on dynamic actions preserved.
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

### Public Beta Channel (`v1.1.0-beta.11` / `1.1.0~beta11` — Independent Beta Repository)
Install and receive automatic Beta updates directly inside Kodi 22 (ideal for Android TV / Google TV — no manual ZIP transfers needed):
1. In Kodi 22, open **Settings → File Manager → Add source** and add:
   `https://bubiweb75.github.io/repository.mediastudio/beta/`
2. Enable **Unknown sources** in **Settings → System → Add-ons**.
3. Open **Add-ons → Install from zip file** → select your Beta source → install `repository.mediastudio.beta-1.0.0.zip`.
4. Open **Install from repository → MEDIA Studio Beta Repository → Look and feel → Skin → MEDIA Studio → Install**.

> Both `MEDIA Studio Repository` (Stable) and `MEDIA Studio Beta Repository` (Beta) can coexist safely. Kodi binds automatic updates to the selected origin repository — Stable-only users never receive beta builds.
>
> *(Optional manual install)* You can also download `skin.mediastudio-1.1.0~beta11.zip` (and `.sha256`) directly from the [v1.1.0-beta.11 Pre-release](https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.1.0-beta.11) and install via **Add-ons → Install from zip file**.

### Switching Between Stable and Beta / Returning to Stable (`v1.0.0`)
1. Open **Add-ons → My add-ons → Look and feel → Skin → MEDIA Studio → Versions**.
2. Select **`1.0.0` (`MEDIA Studio Repository`)** to return to Stable, or **`1.1.0~beta11` (`MEDIA Studio Beta Repository`)** to switch to Beta.
3. Confirm the repository switch. Your customizations in `userdata/addon_data/skin.mediastudio/settings.xml` are preserved automatically, and Kodi updates the add-on's automatic update origin to the selected channel.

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
