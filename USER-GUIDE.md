# User & Settings Guide — MEDIA Studio (`v1.0.0-RC1`)

## 1. Remote / D-Pad Navigation
- **Sidebar (`←` from any screen):** Opens the responsive OLED Glass pushing sidebar directly on the **active section** (`Home`, `Cerca`, `Film`, `Serie TV`, `Collezioni`, `Continua`, `Preferiti`, `Add-on`, `Impostazioni`, `Esci`). Press **`→`** to return to your last selected item.
- **Options Drawer (`→` from header options icon or menu key):**
  - Switch views with live active-view indicator (Phosphor icon + theme highlight + persistent checkmark) vs high-contrast white remote focus.
  - View preferences persist independently for **Movies**, **TV Shows**, **Collections**, and globally across all **TV Episodes** and **Seasons**.
  - Sort field, Sort Direction (`Ascending` / `Descending`), Filter, Watch Status filter, Genres, Collections, Spoiler Guard, and Library Update.
- **Direct Play vs Details:** Pressing **OK** plays/resumes directly by default (configurable in Skin Settings). Open the **Context Menu** (`C` / long-press OK) for Details, My Rating (`1–10`), Mark Watched/Unwatched, Play from Beginning, or Favourites.

---

## 2. Skin Settings (`Impostazioni → Personalizzazione Skin`)

| Section | Options | Notes |
| :--- | :--- | :--- |
| **Tema & Colori (Theme Engine)** | 8 curated palettes (`Royal Blue`, `Ice Blue`, `Emerald`, `Crimson`, `Amber`, `Purple`, `Titanium`, `Pure White`), Custom `#RRGGBB` HEX accent, 5 Ambient Glow levels (`0%`, `25%`, `50%`, `75%`, `100%`) | Compare palettes in live preview without closing the dialog; confirm with **Applica tema** or revert with **Annulla**. |
| **Personalizza Home** | 8 configurable rows: visibility toggle, Up/Down reorder, content source (`Continua`, `Ultimi film`, `Prossimi episodi`, `Ultime serie TV`, `Più apprezzati`, `Film da vedere`, `Suggeriti`, `Episodi recenti`, `Collezioni`, `Preferiti`, `Generi`, `Add-on`), layout (`Poster 2:3` / `Landscape 16:9`), custom title, and Reset | Full 4-way D-pad grid; focus stays pinned on moved rows. |
| **Profili Prestazionali** | `Light` (no glow/animations), `Balanced` (recommended default for Android TV OLED), `Premium` (maximum Ambient Glow & transitions) | Zero realtime blur on all profiles for consistent 60 Hz OLED fluidity. |
| **Libreria & Visualizzazioni** | Default Movies / TV / Episodes views, ClearLogo mode (`Auto`, `Solo testo`, `Logo + Titolo`), **Spoiler Guard** (hides plot & thumbnails of unwatched episodes), Direct Play on OK vs Open Details | Complete plots auto-scroll vertically after `4.5 s` with zero clipped lines; **Trama completa** reader available in Details. |
| **Player OSD** | Toggle real chapter markers (`Player.Chapters`) and chapter label, Source vs Output technical readout | Preserves native Kodi 22 4K HDR10 / HDR10+ / Dolby Vision and audio passthrough without altering player config. |

---

## 3. Player OSD Controls
- Press **OK** during playback to open the minimalist OLED Glass OSD.
- Press **Up (`↑`)** to focus the Apple TV timeline (circular focus cursor appears, playback continues undisturbed).
- Press **Left (`←`) / Right (`→`)** to preview target timestamp and delta (`e.g. 00:33 (+00:30)`), **OK** to seek, **Back** to cancel, **Down (`↓`)** to return to transport controls.
- Open **Audio**, **Sottotitoli**, **Video**, **Segnalibri**, or **Info Tech** directly from the bottom bar.

---

## 4. Optional Add-on Integrations
MEDIA Studio works 100% standalone and automatically enhances the UI when compatible Kodi 22 add-ons are installed by the user:
- **Up Next (`service.upnext`):** Verified on Sony Bravia (`v1.5.1`) — displays binge-watching next-episode prompts automatically during episode end credits without conflicting with MEDIA Studio OSD.
- **Weather (`weather.gismeteo` or any Kodi 22 Weather provider):** Automatically shows current temperature and condition in the Home header and enables the full OLED Glass `MyWeather.xml` forecast screen.
- **Global Search (`script.globalsearch`), Artwork Dump (`script.artwork.dump`), Subtitles (`service.subtitles.*`), TMDb Helper (`plugin.video.themoviedb.helper`):** Fully supported through standard Kodi 22 skin windows and context menus.
