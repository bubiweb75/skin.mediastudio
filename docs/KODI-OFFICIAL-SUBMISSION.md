# Official Kodi Repository (`repo-skins`, branch `piers`) — Submission Dossier

> **Status:** Prepared locally for future submission. **NOT submitted** (requires explicit human approval after public GitHub repository launch).

## 1. Automated `kodi-addon-checker --branch=piers` Status
- **Addon ID:** `skin.mediastudio`
- **Addon Version:** `1.0.0~rc1` (valid Kodi/PEP-440 pre-release format; final submission PR will use `1.0.0`)
- **Required GUI API:** `xbmc.gui` `5.18.0` (Kodi 22 Piers)
- **Assets verified against official rules:**
  - `resources/icon.png`: `512×512` solid RGB PNG (zero transparency)
  - `resources/fanart.jpg`: `1920×1080` RGB JPEG (`41 KiB`)
  - `resources/screenshots/screenshot-01..04.jpg`: four exact `1920×1080` RGB JPEGs (`75–353 KiB`), clean non-copyrighted demo library
- **Localization:** `resource.language.en_gb/strings.po` and `resource.language.it_it/strings.po` (`88` keys each, 100% parity, zero empty strings, PO header compliant)
- **Licenses bundled inside skin:** `LICENSE.txt` (`GPL-2.0-or-later`), `NOTICE.txt`, `fonts/OFL-PlusJakartaSans.txt` (`SIL OFL 1.1`), `fonts/noto_license.txt` (`SIL OFL 1.1`), `media/icons/phosphor/LICENSE-MIT.txt` (`MIT`)
- **Texture packaging:** Raw PNGs only (no pre-compiled `.xbt` committed, compliant with Kodi official TexturePacker pipeline)
- **Hygiene:** Zero `__pycache__` / `.pyc`, zero personal paths/IPs/credentials, zero copyrighted artwork.

---

## 2. Python Component Compatibility Note (Critical for Official `repo-skins` PR)
MEDIA Studio currently bundles two lightweight, pure-stdlib Python 3 helper scripts inside `skin.mediastudio/scripts/`:
1. `scripts/ms_actions.py` — on-demand actions (Theme Engine live preview & HEX generator, 8-row Home Customizer, Watch Status JSON-RPC batch toggle, My Rating 1–10 dialog, Direct Play toggle, Profile presets). Zero background daemon, zero polling.
2. `scripts/ms_monitor.py` — adaptive zero-overhead Library Position Indicator (`X / Y · Z%` + proportional bar; sleeps during playback → `0.0%` CPU).

### Automated vs Manual Review Reality
- **`kodi-addon-checker --branch=piers` (automated CI):** **PASSES** with `0` errors on both scripts (pure Python 3, standard `xbmc`/`xbmcgui`/`xbmcvfs` imports, no blacklisted patterns).
- **Team Kodi Manual `repo-skins` Policy:** Team Kodi's human reviewers enforce separation between XML skins (`repo-skins`) and Python helpers (`repo-scripts`).
  - **For Self-Hosted Repository & Manual ZIP (`v1.0.0-RC1` / `v1.0.0`):** Works out-of-the-box with zero external dependencies and full feature parity.
  - **Before submitting the official PR to `xbmc/repo-skins` (`piers`):** Split `scripts/ms_actions.py` + `scripts/ms_monitor.py` into a companion `script.mediastudio.helper` add-on submitted to `xbmc/repo-scripts` (`piers`), and declare `<import addon="script.mediastudio.helper" version="1.0.0"/>` in `skin.mediastudio/addon.xml`.

---

## 3. Pre-Submission Checklist (Do NOT execute until authorized)
1. Publish public GitHub repositories:
   - `https://github.com/bubiweb75/skin.mediastudio` (resolves the 2 `404` URL warnings in `kodi-addon-checker`)
   - `https://github.com/bubiweb75/repository.mediastudio` (self-hosted auto-update repository via GitHub Pages)
2. Bump `addon.xml` version from `1.0.0~rc1` → `1.0.0` once Release Candidate soak testing is approved.
3. For official `xbmc/repo-skins` (`piers`) PR: split Python helpers into `script.mediastudio.helper` (`repo-scripts`), re-run `kodi-addon-checker --branch=piers --PR skin.mediastudio`, verify **0 errors / 0 warnings**, and submit PR with link to official Kodi Forum support thread.
