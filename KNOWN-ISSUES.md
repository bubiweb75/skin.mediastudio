# Known Issues & Scope Notes — MEDIA Studio (`v1.1.0-beta.10`)

1. **Movies & TV Shows Focus (Public Beta Scope):** Sections for **Music, Photos, Live TV (PVR), Radio, and Games** are under active development for upcoming `v1.1.0` milestones (`MS-13.6+`) and remain hidden in the sidebar until complete.
2. **Untested Platforms:** Only **Android TV 12 (Sony Bravia OLED, Kodi `22.0-BETA1`)** and **Windows 11 x64 (`Kodi 22.0-BETA1`)** have been physically verified so far. Feedback from Linux, LibreELEC, CoreELEC, Shield TV, macOS, and Xbox testers is explicitly requested.
3. **Theme Engine Skin Color Reload (Native Kodi Behavior):** Changing `lookandfeel.skincolors` triggers a Kodi skin reload that closes open modal dialogs. MEDIA Studio handles this with an in-dialog live preview (palette swatch, Ambient Glow wash, accent pill, progress bar) before committing with **Apply Theme**.
4. **Kodi 22 Prerelease Dependency (`xbmc.gui 5.18.0`):** Because Kodi 22 ("Piers") itself is currently in beta, upstream API changes before Kodi 22 final could require minor skin updates.
5. **Single-Season / Partial Library Display:** Kodi's native `videodb://tvshows/titles/<id>/` returns only seasons that have scraped episodes in your local database.
6. **Dynamic Bias Light on Remote/Uncached Artwork:** To maintain `0%` network overhead and smooth TV navigation, the pure-Python artwork sampler reads strictly from Kodi's local thumbnail cache (`special://thumbnails/`) and local files; newly scraped remote artwork receives dynamic bias light as soon as Kodi caches its thumbnail.
