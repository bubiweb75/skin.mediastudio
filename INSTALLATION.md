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

## 2. Public Beta Channel (`v1.1.0-beta.11` / `1.1.0~beta11`) — Opt-In Beta Repository

Beta releases are distributed on an **independent Beta repository** (`repository.mediastudio.beta`) completely isolated from the Stable channel, so stable `v1.0.0` users never receive involuntary beta updates.

### Option A — Direct Install & Automatic Beta Updates (Recommended for Android TV)
1. Open Kodi 22 → **Settings → File Manager → Add source**.
2. Enter URL: `https://bubiweb75.github.io/repository.mediastudio/beta/` and name it `MEDIA Studio Beta`.
3. Go to **Settings → System → Add-ons** and enable **Unknown sources**.
4. Go to **Add-ons → Install from zip file → MEDIA Studio Beta** and select `repository.mediastudio.beta-1.0.0.zip`.
5. Wait for the confirmation notification, then open **Install from repository → MEDIA Studio Beta Repository → Look and feel → Skin → MEDIA Studio → Install**.
6. Accept the prompt to switch skins. Future beta updates (`beta.11 → beta.12 → …`) will be delivered automatically by Kodi.

> **Already on Stable `v1.0.0`?** After installing `repository.mediastudio.beta-1.0.0.zip`, open **Add-ons → My add-ons → Look and feel → Skin → MEDIA Studio → Versions** and select **`1.1.0~beta11` (`MEDIA Studio Beta Repository`)**. Kodi preserves all settings and switches automatic updates to the Beta channel.

### Option B — Manual Beta ZIP
1. Download `skin.mediastudio-1.1.0~beta11.zip` from the [v1.1.0-beta.11 Pre-release](https://github.com/bubiweb75/skin.mediastudio/releases/tag/v1.1.0-beta.11).
2. *(Optional)* Verify integrity using the matching `.sha256` checksum file.
3. In Kodi 22, open **Add-ons → Install from zip file** and select `skin.mediastudio-1.1.0~beta11.zip`.
4. All existing user preferences (`settings.xml`, Home rows, theme palette, view modes) are preserved automatically.

---

## 3. Rolling Back from Beta to Stable (`v1.0.0`)

You can return to stable `v1.0.0` at any time without losing your Kodi library or skin settings:

1. If both repositories are installed, open **Add-ons → My add-ons → Look and feel → Skin → MEDIA Studio → Versions** and select **`1.0.0` (`MEDIA Studio Repository`)**. Confirm the origin switch — Kodi downgrades cleanly to `v1.0.0` and locks automatic updates back to the Stable channel.
2. *(Alternative without Stable repository)* Switch temporarily to **Estuary** (**Settings → Interface → Skin**), install `skin.mediastudio-1.0.0.zip` via **Add-ons → Install from zip file**, and switch back to **MEDIA Studio**.

---

## 4. Clean Uninstall
1. Switch to **Estuary** (**Settings → Interface → Skin**).
2. Open **Add-ons → My add-ons → Look and feel → Skin → MEDIA Studio → Uninstall**.
3. Your video databases, watched states, and media sources are never modified by MEDIA Studio.
