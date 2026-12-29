# Installation Guide — MEDIA Studio (`v1.0.0`)

## Requirements
- **Kodi 22 ("Piers")** with `xbmc.gui` `5.18.0` (verified on Kodi `22.0-BETA1` on Android TV 12 and Windows 11 x64).
- **Kodi 21 (Omega) and older are not supported.**
- Recommended GUI resolution: `1920×1080` (video playback natively supports `4K UHD`, `HDR10`, `HDR10+`, and `Dolby Vision` depending on hardware).
- **Zero mandatory external add-on dependencies.**

---

## Method 1 — Automatic Updates via MEDIA Studio Kodi Repository (Recommended)
1. In Kodi 22, open **Settings → File Manager → Add source** and enter:
   `https://bubiweb75.github.io/repository.mediastudio/`
2. Enable **Unknown sources** in **Settings → System → Add-ons**.
3. Open **Add-ons → Install from zip file** → select the MEDIA Studio source → install **`repository.mediastudio-1.0.0.zip`**.
4. Open **Add-ons → Install from repository → MEDIA Studio Repository → Look and feel → Skin → MEDIA Studio → Install**.
5. Future releases update automatically while preserving all user customizations (`userdata/addon_data/skin.mediastudio/settings.xml`).

---

## Method 2 — Manual Installation from ZIP
1. Download **`skin.mediastudio-1.0.0.zip`** from `https://github.com/bubiweb75/skin.mediastudio/releases` and verify its `SHA-256` checksum (`4E7CCF566BFC1ABF4E60720E8016431F196B0BE9AC4DA01FB474F87575879188`).
2. Open **Settings → System → Add-ons** → enable **Unknown sources**.
3. Open **Add-ons → Install from zip file** → select `skin.mediastudio-1.0.0.zip`.
4. Confirm switching to **MEDIA Studio** when prompted.
5. Recommended initial performance profile: **Balanced** (default).

---

## Upgrading from `v1.0.0-RC1` (`1.0.0~rc1`) or `v0.9.x-beta`
- Installing `1.0.0` over `1.0.0~rc1` (or `v0.9.x-beta`) automatically preserves all user settings stored in `userdata/addon_data/skin.mediastudio/settings.xml` (active palette, Ambient Glow level, 8 Home rows, view preferences, Spoiler Guard, ClearLogo mode, and performance profile) as well as Kodi databases and audio/video settings.
