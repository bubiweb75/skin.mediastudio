# -*- coding: utf-8 -*-
"""MEDIA Studio — Visual Widget Source Picker & Widget Configurator (MS-13.5M.3).

Universal, non-blocking source browser and widget configuration flow for Kodi 22 (Piers):
- Screen A (Custom_1119_WidgetSourcePicker.xml): hierarchical source browser with
  8 initial categories (Movies, TV Shows, Episodes, Collections, Playlists, Favourites,
  Video Add-ons, Compatible Sources), async Files.GetDirectory / Addons.GetAddons worker
  with TTL cache, timeout handling, breadcrumb trail, live preview, and zero accidental playback.
- Screen B (Custom_1120_WidgetConfig.xml): widget configuration panel with custom title,
  source path, artwork format (poster / landscape / square), item limit, sort mode
  (defaulting to original add-on order), live format preview, Save / Cancel.
"""

import json
import os
import threading
import time
import urllib.parse

import xbmc
import xbmcaddon
import xbmcgui

ADDON = xbmcaddon.Addon("skin.mediastudio")
SKIN_PATH = ADDON.getAddonInfo("path")

# Action constants (Kodi xbmcgui)
ACTION_PREVIOUS_MENU = 10
ACTION_NAV_BACK = 92
ACTION_MOVE_UP = 3
ACTION_MOVE_DOWN = 4
ACTION_PAGE_UP = 5
ACTION_PAGE_DOWN = 6
ACTION_MOUSE_MOVE = 107

# In-memory TTL cache shared across dialog sessions within the script invocation
_DIR_CACHE = {}
_CACHE_TTL_SEC = 120.0
_RPC_TIMEOUT_SEC = 12.0

LIMIT_OPTIONS = ["10", "15", "20", "25", "30", "50"]

# (sortby_val, sortorder_val, loc_id, fallback_label)
SORT_OPTIONS = [
    ("none", "ascending", 31595, "Original (add-on default)"),
    ("title", "ascending", 31596, "Title (A-Z)"),
    ("dateadded", "descending", 31597, "Date added (newest)"),
    ("year", "descending", 31598, "Year (newest)"),
    ("rating", "descending", 31599, "Rating (highest)"),
    ("random", "ascending", 31600, "Random"),
]

LAYOUT_OPTIONS = [
    ("poster", 31591, "Poster (2:3)"),
    ("landscape", 31592, "Landscape (16:9)"),
    ("square", 31593, "Square (1:1)"),
]


def _loc(sid, fallback=""):
    try:
        val = ADDON.getLocalizedString(int(sid))
        if val:
            return val
    except Exception:
        pass
    try:
        val = xbmc.getLocalizedString(int(sid))
        if val:
            return val
    except Exception:
        pass
    return fallback


def _log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"[MEDIA Studio Picker] {msg}", level)


def _rpc(method, params=None):
    payload = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        payload["params"] = params
    raw = xbmc.executeJSONRPC(json.dumps(payload))
    if not raw:
        return {}
    return json.loads(raw)


def _rpc_with_timeout(method, params=None, timeout=_RPC_TIMEOUT_SEC):
    """Run JSON-RPC in a daemon thread with timeout so slow/broken add-ons never freeze UI."""
    box = {"res": None, "err": None}

    def _runner():
        try:
            box["res"] = _rpc(method, params)
        except Exception as exc:
            box["err"] = exc

    t = threading.Thread(target=_runner, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        return None, "timeout"
    if box["err"] is not None:
        return None, str(box["err"])
    res = box["res"] or {}
    if "error" in res:
        return None, res["error"].get("message", "RPC error")
    return res.get("result", {}), None


def _get_directory_cached(path, media="video"):
    key = (path, media)
    now = time.monotonic()
    cached = _DIR_CACHE.get(key)
    if cached and (now - cached[0]) < _CACHE_TTL_SEC:
        return cached[1], None

    props = ["title", "art", "thumbnail", "file", "year", "rating", "episode", "season", "showtitle"]
    res, err = _rpc_with_timeout(
        "Files.GetDirectory",
        {"directory": path, "media": media, "properties": props},
        timeout=_RPC_TIMEOUT_SEC,
    )
    if err:
        return None, err
    files = res.get("files") or []
    _DIR_CACHE[key] = (now, files)
    return files, None


def _get_video_addons_cached():
    key = ("__addons__", "video")
    now = time.monotonic()
    cached = _DIR_CACHE.get(key)
    if cached and (now - cached[0]) < _CACHE_TTL_SEC:
        return cached[1], None

    res, err = _rpc_with_timeout(
        "Addons.GetAddons",
        {
            "type": "xbmc.addon.video",
            "enabled": True,
            "properties": ["name", "thumbnail", "summary", "enabled"],
        },
        timeout=_RPC_TIMEOUT_SEC,
    )
    if err:
        return None, err
    addons = [a for a in (res.get("addons") or []) if a.get("enabled", True)]
    addons.sort(key=lambda a: (a.get("name") or a.get("addonid") or "").lower())
    _DIR_CACHE[key] = (now, addons)
    return addons, None


def _get_video_sources_cached():
    key = ("__sources__", "video")
    now = time.monotonic()
    cached = _DIR_CACHE.get(key)
    if cached and (now - cached[0]) < _CACHE_TTL_SEC:
        return cached[1], None

    res, err = _rpc_with_timeout("Files.GetSources", {"media": "video"}, timeout=_RPC_TIMEOUT_SEC)
    if err:
        return None, err
    sources = res.get("sources") or []
    _DIR_CACHE[key] = (now, sources)
    return sources, None


def _pick_best_thumb(entry, layout="poster"):
    art = entry.get("art") or {}
    if layout == "landscape":
        order = ("landscape", "fanart", "thumb", "poster", "icon")
    elif layout == "square":
        order = ("thumb", "icon", "poster", "fanart", "landscape")
    else:
        order = ("poster", "thumb", "icon", "fanart", "landscape")
    for k in order:
        val = art.get(k)
        if val:
            return val
    return entry.get("thumbnail") or ""


def _short_path(path, max_len=64):
    if not path:
        return ""
    s = urllib.parse.unquote(str(path))
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


def _sanitize_title(val):
    return str(val or "").replace(",", " ").replace("(", " ").replace(")", " ").replace('"', "").strip()


def _format_layout_label(layout):
    for key, sid, fb in LAYOUT_OPTIONS:
        if key == layout:
            return _loc(sid, fb)
    return _loc(31591, "Poster (2:3)")


def _format_sort_label(sortby, sortorder="ascending"):
    sb = (sortby or "none").strip().lower()
    if not sb:
        sb = "none"
    for key, _ord, sid, fb in SORT_OPTIONS:
        if key == sb:
            return _loc(sid, fb)
    return _loc(31595, "Original (add-on default)")


def _build_root_categories():
    """8 required initial categories for Screen A."""
    return [
        {
            "kind": "preset_group",
            "id": "cat_movies",
            "label": _loc(31003, "Movies"),
            "sub": _loc(31601, "Recent, in progress, top rated, unwatched, genres"),
            "icon": "icons/phosphor/movies.png",
            "is_phosphor": True,
            "navigable": True,
            "selectable": False,
        },
        {
            "kind": "preset_group",
            "id": "cat_tvshows",
            "label": _loc(31004, "TV Shows"),
            "sub": _loc(31602, "Recent, in progress, top rated, genres"),
            "icon": "icons/phosphor/tv.png",
            "is_phosphor": True,
            "navigable": True,
            "selectable": False,
        },
        {
            "kind": "preset_group",
            "id": "cat_episodes",
            "label": _loc(31428, "Episodes"),
            "sub": _loc(31603, "Next up, recently added, in progress"),
            "icon": "icons/phosphor/film_strip.png",
            "is_phosphor": True,
            "navigable": True,
            "selectable": False,
        },
        {
            "kind": "preset_leaf",
            "id": "cat_sets",
            "label": _loc(31140, "Collections"),
            "sub": "videodb://movies/sets/",
            "path": "videodb://movies/sets/",
            "target": "videos",
            "src": "sets",
            "default_layout": "poster",
            "icon": "icons/phosphor/layers.png",
            "is_phosphor": True,
            "navigable": False,
            "selectable": True,
        },
        {
            "kind": "playlists",
            "id": "cat_playlists",
            "label": _loc(31583, "Playlists"),
            "sub": _loc(31604, "Smart playlists and built-in playlists"),
            "icon": "icons/phosphor/list.png",
            "is_phosphor": True,
            "navigable": True,
            "selectable": False,
        },
        {
            "kind": "preset_leaf",
            "id": "cat_favourites",
            "label": _loc(31408, "Favourites"),
            "sub": "favourites://",
            "path": "favourites://",
            "target": "videos",
            "src": "favourites",
            "default_layout": "landscape",
            "icon": "icons/phosphor/fav.png",
            "is_phosphor": True,
            "navigable": False,
            "selectable": True,
        },
        {
            "kind": "video_addons",
            "id": "cat_addons",
            "label": _loc(31584, "Video Add-ons"),
            "sub": _loc(31605, "Browse installed and enabled video add-ons"),
            "icon": "icons/phosphor/puzzle.png",
            "is_phosphor": True,
            "navigable": True,
            "selectable": False,
        },
        {
            "kind": "compatible_sources",
            "id": "cat_sources",
            "label": _loc(31585, "Compatible Sources"),
            "sub": _loc(31606, "Video sources, library nodes and custom paths"),
            "icon": "icons/phosphor/external.png",
            "is_phosphor": True,
            "navigable": True,
            "selectable": False,
        },
    ]


def _build_preset_children(cat_id):
    if cat_id == "cat_movies":
        return [
            {
                "kind": "preset_leaf",
                "label": _loc(31402, "Recent Movies"),
                "sub": "special://skin/playlists/recent_movies.xsp",
                "path": "special://skin/playlists/recent_movies.xsp",
                "target": "videos",
                "src": "recent_movies",
                "default_layout": "poster",
                "icon": "icons/phosphor/movies.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31005, "Continue Watching"),
                "sub": "special://skin/playlists/continue_watching.xsp",
                "path": "special://skin/playlists/continue_watching.xsp",
                "target": "videos",
                "src": "continue",
                "default_layout": "landscape",
                "icon": "icons/phosphor/play_circle.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31405, "Top Rated"),
                "sub": "special://skin/playlists/top_rated_movies.xsp",
                "path": "special://skin/playlists/top_rated_movies.xsp",
                "target": "videos",
                "src": "top_rated",
                "default_layout": "poster",
                "icon": "icons/phosphor/star.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31406, "Unwatched Movies"),
                "sub": "special://skin/playlists/unwatched_movies.xsp",
                "path": "special://skin/playlists/unwatched_movies.xsp",
                "target": "videos",
                "src": "unwatched",
                "default_layout": "poster",
                "icon": "icons/phosphor/eye.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31407, "Suggested For You"),
                "sub": "special://skin/playlists/suggested_movies.xsp",
                "path": "special://skin/playlists/suggested_movies.xsp",
                "target": "videos",
                "src": "suggested",
                "default_layout": "poster",
                "icon": "icons/phosphor/cinematic.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31410, "Movie Genres"),
                "sub": "videodb://movies/genres/",
                "path": "videodb://movies/genres/",
                "target": "videos",
                "src": "genres",
                "default_layout": "square",
                "icon": "icons/phosphor/layers.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31607, "All Movies"),
                "sub": "videodb://movies/titles/",
                "path": "videodb://movies/titles/",
                "target": "videos",
                "src": "custom",
                "default_layout": "poster",
                "icon": "icons/phosphor/movies.png",
                "is_phosphor": True,
                "selectable": True,
            },
        ]
    if cat_id == "cat_tvshows":
        return [
            {
                "kind": "preset_leaf",
                "label": _loc(31404, "Recent TV Shows"),
                "sub": "special://skin/playlists/recent_tvshows.xsp",
                "path": "special://skin/playlists/recent_tvshows.xsp",
                "target": "videos",
                "src": "recent_tv",
                "default_layout": "poster",
                "icon": "icons/phosphor/tv.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31608, "In-Progress TV Shows"),
                "sub": "videodb://inprogresstvshows/",
                "path": "videodb://inprogresstvshows/",
                "target": "videos",
                "src": "custom",
                "default_layout": "poster",
                "icon": "icons/phosphor/play_circle.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31609, "All TV Shows"),
                "sub": "videodb://tvshows/titles/",
                "path": "videodb://tvshows/titles/",
                "target": "videos",
                "src": "custom",
                "default_layout": "poster",
                "icon": "icons/phosphor/tv.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31610, "TV Show Genres"),
                "sub": "videodb://tvshows/genres/",
                "path": "videodb://tvshows/genres/",
                "target": "videos",
                "src": "custom",
                "default_layout": "square",
                "icon": "icons/phosphor/layers.png",
                "is_phosphor": True,
                "selectable": True,
            },
        ]
    if cat_id == "cat_episodes":
        return [
            {
                "kind": "preset_leaf",
                "label": _loc(31403, "Next Episodes"),
                "sub": "special://skin/playlists/next_episodes.xsp",
                "path": "special://skin/playlists/next_episodes.xsp",
                "target": "videos",
                "src": "next_episodes",
                "default_layout": "landscape",
                "icon": "icons/phosphor/film_strip.png",
                "is_phosphor": True,
                "selectable": True,
            },
            {
                "kind": "preset_leaf",
                "label": _loc(31409, "Recent Episodes"),
                "sub": "videodb://recentlyaddedepisodes/",
                "path": "videodb://recentlyaddedepisodes/",
                "target": "videos",
                "src": "recent_episodes",
                "default_layout": "landscape",
                "icon": "icons/phosphor/clock.png",
                "is_phosphor": True,
                "selectable": True,
            },
        ]
    return []


class WidgetSourcePickerDialog(xbmcgui.WindowXMLDialog):
    """Screen A — Hierarchical Visual Widget Source Picker."""

    LIST_ID = 11910
    PREVIEW_ID = 11920
    BTN_SELECT = 11930
    BTN_BACK = 11931
    BTN_CANCEL = 11932

    def __init__(self, *args, **kwargs):
        self.slot = kwargs.pop("slot", 1)
        self.current_slot_data = kwargs.pop("slot_data", {})
        self.result = None  # dict if user selected a source, None if cancelled
        self._stack = []
        self._items_meta = []
        self._req_seq = 0
        self._preview_seq = 0
        self._closed = False
        self._last_focused_idx = -1
        super().__init__(*args, **kwargs)

    def onInit(self):
        self.setProperty("ms_wp_slot_label", f"{_loc(31382, 'Row')} {self.slot}")
        self.setProperty("ms_wp_hint", "")
        if not self._stack:
            self._push_frame({
                "type": "root",
                "title": _loc(31586, "Categories"),
                "path": "",
                "target": "videos",
            })

    def _current_frame(self):
        return self._stack[-1] if self._stack else None

    def _push_frame(self, frame):
        self._stack.append(frame)
        self._load_frame(frame)

    def _pop_frame(self):
        if len(self._stack) <= 1:
            self._closed = True
            self.result = None
            self.close()
            return
        self._stack.pop()
        self._load_frame(self._stack[-1])

    @staticmethod
    def _format_count(cnt, kind="item"):
        if kind == "category":
            return _loc(31637, "1 category") if cnt == 1 else f"{cnt} {_loc(31638, 'categories')}"
        if kind == "folder":
            return _loc(31639, "1 folder") if cnt == 1 else f"{cnt} {_loc(31640, 'folders')}"
        return _loc(31567, "1 item") if cnt == 1 else f"{cnt} {_loc(31566, 'items')}"

    @staticmethod
    def _is_raw_uri(text):
        t = (text or "").strip().lower()
        return t.startswith(("plugin://", "videodb://", "addons://", "favourites://", "special://", "library://"))

    @classmethod
    def _humanize_path(cls, path, fallback=""):
        if fallback and not cls._is_raw_uri(fallback):
            return fallback
        p = (path or "").strip()
        if not p:
            return ""
        if not cls._is_raw_uri(p):
            return _short_path(p, 60)
        low = p.lower()
        if low.startswith("videodb://movies/"):
            return _loc(31003, "Movies")
        if low.startswith("videodb://tvshows/"):
            return _loc(31004, "TV Shows")
        if low.startswith("videodb://recentlyaddedepisodes"):
            return _loc(31428, "Episodes")
        if low.startswith("favourites://"):
            return _loc(31005, "Favourites")
        if low.startswith("special://"):
            base = os.path.splitext(os.path.basename(p.rstrip("/")))[0]
            return f"{_loc(31584, 'Playlists')} › {base}" if base else _loc(31584, "Playlists")
        if low.startswith("plugin://"):
            aid = p[9:].split("/", 1)[0].split("?", 1)[0]
            return f"{_loc(31585, 'Video Add-ons')} › {aid}" if aid else _loc(31585, "Video Add-ons")
        return _loc(31586, "Compatible Sources")

    def _update_header(self, frame):
        crumb = "  ›  ".join(f.get("title", "") for f in self._stack)
        self.setProperty("ms_wp_breadcrumb", crumb)
        self.setProperty("ms_wp_current_path", "")
        self.setProperty("ms_wp_list_header", frame.get("title", _loc(31586, "Categories")).upper())
        self.setProperty("ms_wp_can_back", "1" if len(self._stack) > 1 else "0")
        can_select_dir = bool(frame.get("selectable") and frame.get("path"))
        self.setProperty("ms_wp_can_select", "1" if can_select_dir else "0")

    def _load_frame(self, frame):
        self._req_seq += 1
        seq = self._req_seq
        self._last_focused_idx = -1
        self.setProperty("ms_wp_hint", "")
        self.setProperty("ms_wp_error", "")
        self._update_header(frame)

        ftype = frame.get("type")
        if ftype == "root":
            self._render_entries(_build_root_categories(), frame)
            return
        if ftype == "preset_group":
            self._render_entries(_build_preset_children(frame.get("cat_id", "")), frame)
            return

        # Async load for playlists, video_addons, compatible_sources, directory (spinner only, no duplicate text)
        self.setProperty("ms_wp_loading", "1")
        self.setProperty("ms_wp_list_count", "")
        self.setProperty("ms_wp_preview_status", "")
        self.setProperty("ms_wp_preview_empty", "")
        self._clear_preview()

        t = threading.Thread(target=self._async_load_worker, args=(seq, dict(frame)), daemon=True)
        t.start()

    def _async_load_worker(self, seq, frame):
        ftype = frame.get("type")
        entries = []
        err_msg = ""

        try:
            if ftype == "video_addons":
                addons, err = _get_video_addons_cached()
                if err:
                    err_msg = _loc(31587, "Unable to read installed add-ons.")
                elif not addons:
                    err_msg = _loc(31588, "No enabled video add-ons found.")
                else:
                    for ad in addons:
                        aid = ad.get("addonid", "")
                        if not aid:
                            continue
                        name = ad.get("name") or aid
                        thumb = ad.get("thumbnail") or ""
                        entries.append({
                            "kind": "directory",
                            "label": name,
                            "sub": f"plugin://{aid}/",
                            "path": f"plugin://{aid}/",
                            "target": "videos",
                            "src": "picker",
                            "default_layout": "poster",
                            "thumb": thumb,
                            "icon": "icons/phosphor/puzzle.png",
                            "is_phosphor": not bool(thumb),
                            "navigable": True,
                            "selectable": True,
                        })

            elif ftype == "playlists":
                # 1. User smart playlists
                files, _err = _get_directory_cached("special://profile/playlists/video/", media="files")
                if files:
                    for f in files:
                        fpath = f.get("file", "")
                        flabel = f.get("label") or os.path.basename(fpath)
                        if not fpath:
                            continue
                        entries.append({
                            "kind": "preset_leaf",
                            "label": flabel,
                            "sub": _short_path(fpath, 56),
                            "path": fpath,
                            "target": "videos",
                            "src": "picker",
                            "default_layout": "poster",
                            "icon": "icons/phosphor/list.png",
                            "is_phosphor": True,
                            "navigable": False,
                            "selectable": True,
                        })
                # 2. Built-in MEDIA Studio smart playlists
                builtin_pl = [
                    (_loc(31005, "Continue Watching"), "special://skin/playlists/continue_watching.xsp", "continue", "landscape"),
                    (_loc(31402, "Recent Movies"), "special://skin/playlists/recent_movies.xsp", "recent_movies", "poster"),
                    (_loc(31403, "Next Episodes"), "special://skin/playlists/next_episodes.xsp", "next_episodes", "landscape"),
                    (_loc(31404, "Recent TV Shows"), "special://skin/playlists/recent_tvshows.xsp", "recent_tv", "poster"),
                    (_loc(31405, "Top Rated"), "special://skin/playlists/top_rated_movies.xsp", "top_rated", "poster"),
                    (_loc(31406, "Unwatched Movies"), "special://skin/playlists/unwatched_movies.xsp", "unwatched", "poster"),
                    (_loc(31407, "Suggested For You"), "special://skin/playlists/suggested_movies.xsp", "suggested", "poster"),
                ]
                for lbl, pth, skey, lay in builtin_pl:
                    entries.append({
                        "kind": "preset_leaf",
                        "label": lbl,
                        "sub": pth,
                        "path": pth,
                        "target": "videos",
                        "src": skey,
                        "default_layout": lay,
                        "icon": "icons/phosphor/list.png",
                        "is_phosphor": True,
                        "navigable": False,
                        "selectable": True,
                    })

            elif ftype == "compatible_sources":
                # Video sources configured in Kodi
                sources, _err = _get_video_sources_cached()
                for s in (sources or []):
                    spath = s.get("file", "")
                    slabel = s.get("label") or spath
                    if not spath:
                        continue
                    entries.append({
                        "kind": "directory",
                        "label": slabel,
                        "sub": _short_path(spath, 56),
                        "path": spath,
                        "target": "videos",
                        "src": "picker",
                        "default_layout": "poster",
                        "icon": "icons/phosphor/folder.png",
                        "is_phosphor": True,
                        "navigable": True,
                        "selectable": True,
                    })
                # Video library root node
                entries.append({
                    "kind": "directory",
                    "label": _loc(31611, "Video Library Nodes"),
                    "sub": "library://video/",
                    "path": "library://video/",
                    "target": "videos",
                    "src": "picker",
                    "default_layout": "poster",
                    "icon": "icons/phosphor/layers.png",
                    "is_phosphor": True,
                    "navigable": True,
                    "selectable": True,
                })
                # Manual custom path (preserves beta.11 advanced workflow)
                entries.append({
                    "kind": "manual_path",
                    "label": _loc(31524, "Custom source (plugin:// or playlist path)…"),
                    "sub": _loc(31612, "Enter or edit a direct plugin:// or special:// path"),
                    "path": self.current_slot_data.get("path", "plugin://"),
                    "target": "videos",
                    "src": "custom",
                    "default_layout": self.current_slot_data.get("layout", "poster"),
                    "icon": "icons/phosphor/external.png",
                    "is_phosphor": True,
                    "navigable": False,
                    "selectable": True,
                })

            elif ftype == "directory":
                path = frame.get("path", "")
                media = frame.get("media", "video")
                files, err = _get_directory_cached(path, media=media)
                if err == "timeout":
                    err_msg = _loc(31589, "Timeout: the source did not respond in time.")
                elif err:
                    err_msg = _loc(31590, "Source unavailable or returned an error.")
                elif not files:
                    err_msg = _loc(31616, "This directory is empty.")
                else:
                    # Populate list: folders are navigable, files are shown as non-playable preview entries
                    for f in files:
                        fpath = f.get("file", "")
                        flabel = f.get("title") or f.get("label") or os.path.basename(fpath) or "?"
                        is_dir = f.get("filetype") == "directory"
                        thumb = _pick_best_thumb(f, "poster")
                        sub = _loc(31613, "Folder — press OK to browse") if is_dir else _loc(31614, "Playable item (preview only)")
                        entries.append({
                            "kind": "directory" if is_dir else "playable_item",
                            "label": flabel,
                            "sub": sub,
                            "path": fpath,
                            "target": frame.get("target", "videos"),
                            "src": "picker",
                            "default_layout": "poster",
                            "thumb": thumb,
                            "icon": "icons/phosphor/folder.png" if is_dir else "icons/phosphor/play.png",
                            "is_phosphor": not bool(thumb),
                            "navigable": is_dir,
                            "is_playable": not is_dir,
                            "selectable": is_dir,
                        })
        except Exception as exc:
            _log(f"async load error: {exc}", xbmc.LOGWARNING)
            err_msg = _loc(31590, "Source unavailable or returned an error.")

        if self._closed or seq != self._req_seq:
            return

        self.setProperty("ms_wp_loading", "0")
        if err_msg:
            self._items_meta = []
            try:
                self.getControl(self.LIST_ID).reset()
            except Exception:
                pass
            self.setProperty("ms_wp_error", err_msg)
            self.setProperty("ms_wp_list_count", "0")
            self.setProperty("ms_wp_preview_title", frame.get("title", ""))
            self.setProperty("ms_wp_preview_sub", _short_path(frame.get("path", ""), 64))
            self.setProperty("ms_wp_preview_status", "")
            self.setProperty("ms_wp_preview_empty", err_msg)
            self._clear_preview()
            # Move focus to Back/Cancel so user is never stranded on hidden list
            try:
                if len(self._stack) > 1:
                    self.setFocusId(self.BTN_BACK)
                else:
                    self.setFocusId(self.BTN_CANCEL)
            except Exception:
                pass
            return

        self._render_entries(entries, frame)

        # If we are inside a real directory, render its items directly into the preview panel!
        if ftype == "directory":
            self._render_preview_from_entries(frame.get("title", ""), frame.get("path", ""), entries)

    def _render_entries(self, entries, frame):
        self._items_meta = entries
        self.setProperty("ms_wp_loading", "0")
        self.setProperty("ms_wp_error", "")
        cnt = len(entries)
        ftype = frame.get("type")
        if ftype == "root":
            cnt_kind = "category"
        elif entries and all(e.get("navigable") for e in entries):
            cnt_kind = "folder"
        else:
            cnt_kind = "item"
        self.setProperty("ms_wp_list_count", self._format_count(cnt, cnt_kind))

        try:
            ctrl = self.getControl(self.LIST_ID)
            ctrl.reset()
            list_items = []
            for e in entries:
                raw_sub = e.get("sub", "")
                clean_sub = "" if self._is_raw_uri(raw_sub) else raw_sub
                li = xbmcgui.ListItem(label=e.get("label", ""), label2=clean_sub)
                is_ph = e.get("is_phosphor", True)
                li.setProperty("ms_is_phosphor", "1" if is_ph else "0")
                li.setProperty("ms_navigable", "1" if e.get("navigable") else "0")
                li.setProperty("ms_is_playable", "1" if e.get("is_playable") else "0")
                if is_ph:
                    li.setArt({"icon": e.get("icon", "icons/phosphor/folder.png")})
                else:
                    li.setArt({"thumb": e.get("thumb", ""), "icon": e.get("icon", "icons/phosphor/folder.png")})
                list_items.append(li)
            ctrl.addItems(list_items)
            self.setFocusId(self.LIST_ID)
        except Exception as exc:
            _log(f"render_entries error: {exc}", xbmc.LOGWARNING)

        # Trigger initial preview for first item if not already a directory frame
        if frame.get("type") != "directory":
            self._update_preview_for_focus(force=True)

    def _clear_preview(self):
        try:
            self.getControl(self.PREVIEW_ID).reset()
        except Exception:
            pass

    def _render_preview_from_entries(self, title, path, entries):
        self.setProperty("ms_wp_preview_title", title)
        crumb = "  ›  ".join(f.get("title", "") for f in self._stack)
        self.setProperty("ms_wp_preview_sub", self._humanize_path(path, crumb))
        cnt = len(entries)
        cnt_kind = "folder" if (entries and all(e.get("navigable") for e in entries)) else "item"
        self.setProperty("ms_wp_preview_status", self._format_count(cnt, cnt_kind))
        if not entries:
            self.setProperty("ms_wp_preview_empty", _loc(31616, "This directory is empty."))
            self._clear_preview()
            return
        self.setProperty("ms_wp_preview_empty", "")
        try:
            pctrl = self.getControl(self.PREVIEW_ID)
            pctrl.reset()
            pitems = []
            for e in entries[:8]:
                li = xbmcgui.ListItem(label=e.get("label", ""))
                thumb = e.get("thumb", "")
                icon = e.get("icon", "icons/phosphor/folder.png")
                li.setArt({"thumb": thumb, "icon": icon})
                pitems.append(li)
            pctrl.addItems(pitems)
        except Exception as exc:
            _log(f"render_preview error: {exc}", xbmc.LOGWARNING)

    def _update_preview_for_focus(self, force=False):
        frame = self._current_frame()
        if not frame or not self._items_meta:
            return
        try:
            idx = self.getControl(self.LIST_ID).getSelectedPosition()
        except Exception:
            return
        if idx < 0 or idx >= len(self._items_meta):
            return
        if not force and idx == self._last_focused_idx:
            return
        self._last_focused_idx = idx
        item = self._items_meta[idx]

        # If we are inside a directory, keep the directory itself selectable and previewed
        if frame.get("type") == "directory":
            self.setProperty("ms_wp_can_select", "1" if frame.get("path") else "0")
            return

        # Otherwise (root / preset_group / playlists / video_addons / compatible_sources)
        self.setProperty("ms_wp_preview_title", item.get("label", ""))
        raw_sub = item.get("sub", "")
        crumb = "  ›  ".join(f.get("title", "") for f in self._stack)
        self.setProperty("ms_wp_preview_sub", self._humanize_path(item.get("path", ""), "" if self._is_raw_uri(raw_sub) else (raw_sub or crumb)))
        can_sel = bool(item.get("selectable") and item.get("path"))
        self.setProperty("ms_wp_can_select", "1" if can_sel else "0")

        if item.get("kind") in ("preset_leaf", "directory") and item.get("path"):
            self._load_preview_async(item.get("path"), item.get("label", ""))
        else:
            self._clear_preview()
            self.setProperty("ms_wp_preview_status", "")
            self.setProperty("ms_wp_preview_empty", _loc(31615, "Press OK to explore this category."))

    def _load_preview_async(self, path, title):
        self._preview_seq += 1
        pseq = self._preview_seq
        self.setProperty("ms_wp_preview_status", "")
        self.setProperty("ms_wp_preview_empty", _loc(31582, "Loading…"))
        self._clear_preview()

        def _worker():
            files, err = _get_directory_cached(path, media="video")
            if self._closed or pseq != self._preview_seq:
                return
            if err:
                self.setProperty("ms_wp_preview_status", "")
                self.setProperty("ms_wp_preview_empty", _loc(31590, "Source unavailable or returned an error."))
                return
            if not files:
                self.setProperty("ms_wp_preview_status", f"0 {_loc(31566, 'items')}")
                self.setProperty("ms_wp_preview_empty", _loc(31616, "This directory is empty."))
                return
            entries = []
            for f in files[:8]:
                entries.append({
                    "label": f.get("title") or f.get("label") or "?",
                    "thumb": _pick_best_thumb(f, "poster"),
                    "icon": "icons/phosphor/folder.png" if f.get("filetype") == "directory" else "icons/phosphor/movies.png",
                })
            self._render_preview_from_entries(title, path, entries)
            cnt = len(files)
            self.setProperty("ms_wp_preview_status", f"{cnt} {_loc(31566, 'items')}" if cnt != 1 else _loc(31567, "1 item"))

        threading.Thread(target=_worker, daemon=True).start()

    def _confirm_selection(self, title, path, target="videos", src="picker", default_layout="poster"):
        crumb = "  ›  ".join(f.get("title", "") for f in self._stack)
        if title and (not self._stack or self._stack[-1].get("title") != title):
            crumb = f"{crumb}  ›  {title}" if crumb else title
        self.result = {
            "title": _sanitize_title(title) or _loc(31526, "Custom Widget"),
            "path": path.strip(),
            "breadcrumb": crumb,
            "target": target or "videos",
            "src": src or "picker",
            "layout": default_layout or "poster",
        }
        self._closed = True
        self.close()

    def onAction(self, action):
        aid = action.getId()
        if aid in (ACTION_PREVIOUS_MENU, ACTION_NAV_BACK):
            self._pop_frame()
            return
        if aid in (ACTION_MOVE_UP, ACTION_MOVE_DOWN, ACTION_PAGE_UP, ACTION_PAGE_DOWN, ACTION_MOUSE_MOVE):
            if self.getFocusId() == self.LIST_ID:
                self._update_preview_for_focus()

    def onClick(self, controlId):
        if controlId == self.BTN_CANCEL:
            self._closed = True
            self.result = None
            self.close()
            return

        if controlId == self.BTN_BACK:
            self._pop_frame()
            return

        if controlId == self.BTN_SELECT:
            frame = self._current_frame()
            if frame and frame.get("type") == "directory" and frame.get("path"):
                self._confirm_selection(
                    title=frame.get("title", ""),
                    path=frame.get("path", ""),
                    target=frame.get("target", "videos"),
                    src=frame.get("src", "picker"),
                    default_layout=frame.get("default_layout", "poster"),
                )
                return
            # Otherwise select focused leaf/addon
            try:
                idx = self.getControl(self.LIST_ID).getSelectedPosition()
                if 0 <= idx < len(self._items_meta):
                    it = self._items_meta[idx]
                    if it.get("kind") == "manual_path":
                        self._prompt_manual_path()
                        return
                    if it.get("selectable") and it.get("path"):
                        self._confirm_selection(
                            title=it.get("label", ""),
                            path=it.get("path", ""),
                            target=it.get("target", "videos"),
                            src=it.get("src", "picker"),
                            default_layout=it.get("default_layout", "poster"),
                        )
            except Exception:
                pass
            return

        if controlId == self.LIST_ID:
            try:
                idx = self.getControl(self.LIST_ID).getSelectedPosition()
            except Exception:
                return
            if not (0 <= idx < len(self._items_meta)):
                return
            item = self._items_meta[idx]
            kind = item.get("kind")

            if kind == "preset_group":
                self._push_frame({"type": "preset_group", "cat_id": item["id"], "title": item["label"], "path": ""})
            elif kind == "video_addons":
                self._push_frame({"type": "video_addons", "title": item["label"], "path": "addons://sources/video/"})
            elif kind == "playlists":
                self._push_frame({"type": "playlists", "title": item["label"], "path": "special://profile/playlists/video/"})
            elif kind == "compatible_sources":
                self._push_frame({"type": "compatible_sources", "title": item["label"], "path": ""})
            elif kind == "directory":
                self._push_frame({
                    "type": "directory",
                    "title": item["label"],
                    "path": item["path"],
                    "target": item.get("target", "videos"),
                    "src": item.get("src", "picker"),
                    "default_layout": item.get("default_layout", "poster"),
                    "selectable": True,
                })
            elif kind == "preset_leaf":
                self._confirm_selection(
                    title=item["label"],
                    path=item["path"],
                    target=item.get("target", "videos"),
                    src=item.get("src", "picker"),
                    default_layout=item.get("default_layout", "poster"),
                )
            elif kind == "manual_path":
                self._prompt_manual_path()
            elif kind == "playable_item":
                # Never auto-play during source selection!
                self.setProperty("ms_wp_hint", _loc(31617, "Playable item — press «Select this source» to use the current folder."))

    def _prompt_manual_path(self):
        default_p = self.current_slot_data.get("path") or "plugin://"
        entered = xbmcgui.Dialog().input(
            _loc(31525, "Enter widget path (e.g. plugin://… or special://…)"),
            defaultt=default_p,
            type=xbmcgui.INPUT_ALPHANUM,
        )
        if not entered or not entered.strip():
            return
        self._confirm_selection(
            title=self.current_slot_data.get("display_title") or _loc(31526, "Custom Widget"),
            path=entered.strip(),
            target="videos",
            src="custom",
            default_layout=self.current_slot_data.get("layout", "poster"),
        )


class WidgetConfigDialog(xbmcgui.WindowXMLDialog):
    """Screen B — Widget Configuration Panel."""

    BTN_TITLE = 12010
    BTN_SOURCE = 12011
    BTN_LAYOUT = 12012
    BTN_LIMIT = 12013
    BTN_SORT = 12014
    PANEL_POSTER = 12020
    PANEL_LANDSCAPE = 12021
    PANEL_SQUARE = 12022
    BTN_SAVE = 12030
    BTN_CHANGE_SRC = 12031
    BTN_CANCEL = 12032

    def __init__(self, *args, **kwargs):
        self.slot = kwargs.pop("slot", 1)
        self.config = dict(kwargs.pop("config", {}))
        self.action_result = "cancel"  # "save" | "change_source" | "cancel"
        self._preview_files = []
        self._closed = False
        super().__init__(*args, **kwargs)

    def onInit(self):
        self.setProperty("ms_wc_slot_label", f"{_loc(31382, 'Row')} {self.slot}")
        self._sync_properties()
        self._load_preview_async()

    def _sync_properties(self):
        title = self.config.get("title") or self.config.get("display_title") or _loc(31526, "Custom Widget")
        path = self.config.get("path", "")
        layout = self.config.get("layout", "poster")
        if layout not in ("poster", "landscape", "square"):
            layout = "poster"
            self.config["layout"] = layout
        limit = str(self.config.get("limit") or "15")
        sortby = (self.config.get("sortby") or "none").strip().lower()
        sortorder = (self.config.get("sortorder") or "ascending").strip().lower()

        self.setProperty("ms_wc_title", title)
        self.setProperty("ms_wc_path", path)
        readable_src = WidgetSourcePickerDialog._humanize_path(path, self.config.get("breadcrumb", ""))
        self.setProperty("ms_wc_source_display", readable_src)
        self.setProperty("ms_wc_layout", layout)
        self.setProperty("ms_wc_layout_label", _format_layout_label(layout))
        max_lbl = f"{_loc(31642, 'Max')} {limit}"
        self.setProperty("ms_wc_limit_label", max_lbl)
        self.setProperty("ms_wc_sort_label", _format_sort_label(sortby, sortorder))
        self.setProperty(
            "ms_wc_meta_line",
            f"{_format_layout_label(layout)}  ·  {max_lbl}  ·  {_format_sort_label(sortby, sortorder)}",
        )
        self._render_preview_panels()

    def _load_preview_async(self):
        path = self.config.get("path", "")
        if not path:
            self.setProperty("ms_wc_preview_status", "")
            self.setProperty("ms_wc_preview_empty", _loc(31616, "This directory is empty."))
            return
        self.setProperty("ms_wc_preview_status", _loc(31582, "Loading…"))
        self.setProperty("ms_wc_preview_empty", _loc(31582, "Loading…"))

        def _worker():
            files, err = _get_directory_cached(path, media="video")
            if self._closed:
                return
            if err:
                self._preview_files = []
                self.setProperty("ms_wc_preview_status", "")
                self.setProperty("ms_wc_preview_empty", _loc(31590, "Source unavailable or returned an error."))
                return
            if not files:
                self._preview_files = []
                self.setProperty("ms_wc_preview_status", f"0 {_loc(31566, 'items')}")
                self.setProperty("ms_wc_preview_empty", _loc(31616, "This directory is empty."))
                return
            self._preview_files = files
            cnt = len(files)
            self.setProperty("ms_wc_preview_status", f"{cnt} {_loc(31641, 'available')}")
            self.setProperty("ms_wc_preview_empty", "")
            self._render_preview_panels()

        threading.Thread(target=_worker, daemon=True).start()

    def _render_preview_panels(self):
        if not self._preview_files:
            return
        layout = self.config.get("layout", "poster")
        panel_id = self.PANEL_POSTER if layout == "poster" else (self.PANEL_LANDSCAPE if layout == "landscape" else self.PANEL_SQUARE)
        max_items = 4 if layout in ("poster", "landscape") else 6
        try:
            ctrl = self.getControl(panel_id)
            ctrl.reset()
            items = []
            for f in self._preview_files[:max_items]:
                li = xbmcgui.ListItem(label=f.get("title") or f.get("label") or "?")
                thumb = _pick_best_thumb(f, layout)
                icon = "icons/phosphor/folder.png" if f.get("filetype") == "directory" else "icons/phosphor/movies.png"
                li.setArt({"thumb": thumb, "icon": icon})
                items.append(li)
            ctrl.addItems(items)
        except Exception as exc:
            _log(f"config preview render error: {exc}", xbmc.LOGWARNING)

    def onAction(self, action):
        if action.getId() in (ACTION_PREVIOUS_MENU, ACTION_NAV_BACK):
            self.action_result = "cancel"
            self._closed = True
            self.close()

    def onClick(self, controlId):
        if controlId == self.BTN_CANCEL:
            self.action_result = "cancel"
            self._closed = True
            self.close()
            return

        if controlId in (self.BTN_SOURCE, self.BTN_CHANGE_SRC):
            self.action_result = "change_source"
            self._closed = True
            self.close()
            return

        if controlId == self.BTN_SAVE:
            self.action_result = "save"
            self._closed = True
            self.close()
            return

        if controlId == self.BTN_TITLE:
            cur_t = self.config.get("title") or self.config.get("display_title") or ""
            kb = xbmcgui.Dialog().input(
                f"{_loc(31507, 'Custom title for Row')} {self.slot}",
                defaultt=cur_t,
                type=xbmcgui.INPUT_ALPHANUM,
            )
            if kb and kb.strip():
                self.config["title"] = _sanitize_title(kb)
                self._sync_properties()
            return

        if controlId == self.BTN_LAYOUT:
            keys = [x[0] for x in LAYOUT_OPTIONS]
            cur = self.config.get("layout", "poster")
            nxt = keys[(keys.index(cur) + 1) % len(keys)] if cur in keys else "poster"
            self.config["layout"] = nxt
            self._sync_properties()
            return

        if controlId == self.BTN_LIMIT:
            cur = str(self.config.get("limit") or "15")
            nxt = LIMIT_OPTIONS[(LIMIT_OPTIONS.index(cur) + 1) % len(LIMIT_OPTIONS)] if cur in LIMIT_OPTIONS else "15"
            self.config["limit"] = nxt
            self._sync_properties()
            return

        if controlId == self.BTN_SORT:
            keys = [x[0] for x in SORT_OPTIONS]
            cur = (self.config.get("sortby") or "none").strip().lower()
            idx = (keys.index(cur) + 1) % len(keys) if cur in keys else 0
            sb, so, _sid, _fb = SORT_OPTIONS[idx]
            self.config["sortby"] = sb
            self.config["sortorder"] = so
            self._sync_properties()
            return


def run_widget_picker_flow(slot, current_slot_data, start_in_config=False):
    """Run the interactive Screen A <-> Screen B flow.

    Returns updated slot dict on Save, or None on Cancel (zero side effects).
    """
    working = dict(current_slot_data)
    if not working.get("sortby"):
        working["sortby"] = "none"
    if not working.get("sortorder"):
        working["sortorder"] = "ascending"

    step = "config" if start_in_config else "picker"

    while True:
        if step == "picker":
            dlg_a = WidgetSourcePickerDialog(
                "Custom_1119_WidgetSourcePicker.xml",
                SKIN_PATH,
                "default",
                "1080i",
                slot=slot,
                slot_data=working,
            )
            dlg_a.doModal()
            picked = dlg_a.result
            del dlg_a
            if not picked:
                return None
            # Preserve existing limit/hidden, apply picked source defaults (original sort preserved!)
            working["src"] = picked["src"]
            working["title"] = picked["title"]
            working["display_title"] = picked["title"]
            working["path"] = picked["path"]
            working["target"] = picked.get("target", "videos")
            working["layout"] = picked.get("layout", "poster")
            working["sortby"] = "none"
            working["sortorder"] = "ascending"
            step = "config"

        elif step == "config":
            dlg_b = WidgetConfigDialog(
                "Custom_1120_WidgetConfig.xml",
                SKIN_PATH,
                "default",
                "1080i",
                slot=slot,
                config=working,
            )
            dlg_b.doModal()
            res = dlg_b.action_result
            updated = dict(dlg_b.config)
            del dlg_b
            if res == "save":
                return updated
            if res == "change_source":
                working = updated
                step = "picker"
                continue
            return None
