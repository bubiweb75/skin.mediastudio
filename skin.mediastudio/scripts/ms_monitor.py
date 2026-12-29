"""MEDIA Studio — Ultra-lightweight adaptive Library Position Monitor.

Zero-overhead design:
- Suspends polling during video playback (2.5s sleep -> 0.00% CPU during 4K HDR playback).
- Sleeps 1.0s outside library/favourites windows (no Container.* reads).
- Uses adaptive backoff inside libraries:
  * Active D-pad navigation (change within 1.2s): 0.10s tick (instant visual update)
  * Idle 1.2s..6.0s: 0.40s tick
  * Idle > 6.0s: 1.00s tick
- Exits cleanly on Kodi shutdown or skin switch.
"""
import time
import xbmc
import xbmcgui

HOME_WIN = xbmcgui.Window(10000)
PROP_ALIVE = "ms_monitor_alive"
PROP_TEXT = "ms_lib_pos_text"
PROP_PCT = "ms_lib_pos_pct"
SKIN_ID = "skin.mediastudio"


def _clear_props() -> None:
    HOME_WIN.clearProperty(PROP_TEXT)
    HOME_WIN.clearProperty(PROP_PCT)


def main() -> None:
    prev = HOME_WIN.getProperty(PROP_ALIVE)
    if prev:
        try:
            if time.monotonic() - float(prev) < 6.0:
                return
        except Exception:
            pass

    monitor = xbmc.Monitor()
    player = xbmc.Player()
    last_key = None
    last_change = 0.0
    last_hb = 0.0

    try:
        while not monitor.abortRequested():
            now = time.monotonic()
            if now - last_hb >= 5.0:
                if xbmc.getSkinDir() != SKIN_ID:
                    break
                HOME_WIN.setProperty(PROP_ALIVE, str(now))
                last_hb = now

            # Zero overhead during video playback (4K HDR / Dolby Vision)
            if player.isPlayingVideo():
                if last_key is not None:
                    _clear_props()
                    last_key = None
                if monitor.waitForAbort(2.5):
                    break
                continue

            # Zero Container.* reads outside video libraries / favourites
            if not xbmc.getCondVisibility("Window.IsActive(videos) | Window.IsActive(10060)"):
                if last_key is not None:
                    _clear_props()
                    last_key = None
                if monitor.waitForAbort(1.0):
                    break
                continue

            if not xbmc.getCondVisibility("ListItem.IsParentFolder"):
                num_s = xbmc.getInfoLabel("Container.NumItems")
                cur_s = xbmc.getInfoLabel("Container.CurrentItem")
                try:
                    num = int(num_s) if num_s else 0
                    cur = int(cur_s) if cur_s else 0
                except ValueError:
                    num, cur = 0, 0

                key = (cur, num)
                if key != last_key:
                    last_key = key
                    last_change = now
                    if num <= 0:
                        _clear_props()
                    elif num == 1:
                        HOME_WIN.setProperty(PROP_TEXT, "1 / 1 · 100%")
                        HOME_WIN.setProperty(PROP_PCT, "100")
                    else:
                        c = max(1, min(cur if cur > 0 else 1, num))
                        pct = max(1, min(100, int(round((c * 100.0) / num))))
                        HOME_WIN.setProperty(PROP_TEXT, f"{c} / {num} · {pct}%")
                        HOME_WIN.setProperty(PROP_PCT, str(pct))

            idle = now - last_change
            if idle < 1.2:
                delay = 0.10
            elif idle < 6.0:
                delay = 0.40
            else:
                delay = 1.00

            if monitor.waitForAbort(delay):
                break
    finally:
        _clear_props()
        HOME_WIN.clearProperty(PROP_ALIVE)


if __name__ == "__main__":
    main()
