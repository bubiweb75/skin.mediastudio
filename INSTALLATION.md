# Installation & Rollback Guide — MEDIA Studio (Kodi 22 Piers)

> **Requirement:** **Kodi 22 ("Piers")** with `xbmc.gui 5.18.0` (`1920×1080` GUI optimized for 4K TVs with native 4K HDR10 / Dolby Vision video playback). Kodi 21 (Omega) and older are not supported.

---

## 1. Stable Channel (`v1.0.0`) — Recommended for Daily Use

### Option A — Automatic Updates via Official MEDIA Studio Repository
1. Open Kodi 22 → **Settings → File Manager → Add source**.
2. Enter URL: `https://bubiweb75.github.io/repository.mediastudio/` and name it `MEDIA Studio`.
3. Go to **Settings → System → Add-ons** and enable **Unknown sources**.
4. Go to **Add-ons → Install from zip file → MEDIA Studio** and select `repository.mediastudio-1.0.0.zip`.
5. Wait for the confirmation notification, then open **Install from repository → MEDIA Studio Repository → Look and feel → Skin → MEDIA Studio → Install**.
6. Accept the prompt to switch skins.

### Option B — Manual Stable ZIP
Download `skin.mediastudio-1.0.0.zip` from [GitHub Releases](https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.0.0) and install via **Add-ons → Install from zip file**.

---

## 2. Public Beta Channel (`v1.1.0-beta.10` / `1.1.0~beta10`) — Opt-In Testing

Beta releases are distributed exclusively via GitHub Pre-releases so that stable `v1.0.0` repository users never receive involuntary beta updates.

1. Download `skin.mediastudio-1.1.0~beta10.zip` from the [v1.1.0-beta.10 Pre-release](https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.1.0-beta.10).
2. *(Optional)* Verify integrity using the matching `.sha256` checksum file.
3. In Kodi 22, open **Add-ons → Install from zip file** and select `skin.mediastudio-1.1.0~beta10.zip`.
4. If upgrading from `v1.0.0`, all user preferences (`settings.xml`, Home rows, theme palette, view modes) are preserved automatically.
5. **Upgrading to future stable `v1.1.0`:** Version `1.1.0~beta10` uses official Kodi prerelease ordering (`1.0.0 < 1.1.0~beta10 < 1.1.0`). To receive the automatic upgrade when final stable `v1.1.0` is published, install `repository.mediastudio-1.0.0.zip` (Section 1A above) and ensure automatic updates are enabled for MEDIA Studio in Kodi. Without the repository installed, you can simply install the future stable `v1.1.0` ZIP manually.

---

## 3. Rolling Back from Beta to Stable (`v1.0.0`)

You can return to stable `v1.0.0` at any time without losing your Kodi library or skin settings:

1. Open **Settings → Interface → Skin** and switch temporarily to **Estuary**.
2. Reinstall `v1.0.0` via **Install from repository → MEDIA Studio Repository → Look and feel → Skin → MEDIA Studio → Install**, OR install `skin.mediastudio-1.0.0.zip` via **Add-ons → Install from zip file**.
3. Switch back to **MEDIA Studio** in **Settings → Interface → Skin**.

---

## 4. Clean Uninstall
1. Switch to **Estuary** (**Settings → Interface → Skin**).
2. Open **Add-ons → My add-ons → Look and feel → Skin → MEDIA Studio → Uninstall**.
3. Your video databases, watched states, and media sources are never modified by MEDIA Studio.
