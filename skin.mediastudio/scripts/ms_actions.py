# -*- coding: utf-8 -*-
"""MEDIA Studio 0.9.0-beta lightweight on-demand action helper.
Zero daemon, zero polling, pure Python stdlib (optional PIL fast-path for artwork sampling).
Invoked via RunScript(special://skin/scripts/ms_actions.py, action=..., ...).
"""
import colorsys
import json
import os
import re
import struct
import sys
import time
import unicodedata
import zlib
import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

_ADDON = xbmcaddon.Addon("skin.mediastudio")


def loc(sid, fallback=""):
    """Return Kodi-localized skin string (en_gb / it_it) for the given string ID."""
    val = _ADDON.getLocalizedString(sid) or xbmc.getLocalizedString(sid)
    return val if val else fallback

PRESET_THEMES = {
    "defaults": ("Royal Blue", "2563EB"),
    "IceBlue": ("Ice Blue", "06B6D4"),
    "Emerald": ("Emerald", "059669"),
    "Crimson": ("Crimson", "DC2626"),
    "Amber": ("Amber", "D97706"),
    "Purple": ("Purple", "7C3AED"),
    "Titanium": ("Titanium", "A1A1AA"),
    "PureWhite": ("Pure White", "E5E7EB"),
}

HOME_SOURCES = [
    ("continue", 31005, "special://skin/playlists/continue_watching.xsp", "videos", "landscape"),
    ("recent_movies", 31402, "special://skin/playlists/recent_movies.xsp", "videos", "poster"),
    ("next_episodes", 31403, "special://skin/playlists/next_episodes.xsp", "videos", "landscape"),
    ("recent_tv", 31404, "special://skin/playlists/recent_tvshows.xsp", "videos", "poster"),
    ("top_rated", 31405, "special://skin/playlists/top_rated_movies.xsp", "videos", "poster"),
    ("unwatched", 31406, "special://skin/playlists/unwatched_movies.xsp", "videos", "poster"),
    ("suggested", 31407, "special://skin/playlists/suggested_movies.xsp", "videos", "poster"),
    ("recent_episodes", 31409, "special://skin/playlists/recent_episodes.xsp", "videos", "landscape"),
    ("sets", 31140, "videodb://movies/sets/", "videos", "poster"),
    ("favourites", 31408, "favourites://", "videos", "landscape"),
    ("genres", 31410, "videodb://movies/genres/", "videos", "landscape"),
    ("addons", 31411, "addons://sources/video/", "videos", "landscape"),
]

LEGACY_IT_HOME_TITLES = {
    "Continua a guardare",
    "Ultimi film aggiunti",
    "Prossimi episodi",
    "Ultime serie TV",
    "Più apprezzati",
    "Film da vedere",
    "Suggeriti dalla libreria",
    "Episodi recenti",
    "Collezioni",
    "I miei Preferiti",
    "Esplora per genere",
    "Add-on video",
}

DEFAULT_HOME_SLOTS = [
    "continue",
    "recent_movies",
    "next_episodes",
    "recent_tv",
    "top_rated",
    "unwatched",
    "suggested",
    "favourites",
]

# MS-13.3: Full Kodi 18-section sidebar registry.
# Sections with implemented=False remain strictly hidden and non-activatable until MS-13.6!
SIDEBAR_REGISTRY = [
    {"id": "home", "loc": 31001, "implemented": True, "locked": True, "pinned": False},
    {"id": "search", "loc": 31002, "implemented": True, "locked": False, "pinned": False},
    {"id": "movies", "loc": 31003, "implemented": True, "locked": False, "pinned": False},
    {"id": "tvshows", "loc": 31004, "implemented": True, "locked": False, "pinned": False},
    {"id": "sets", "loc": 31140, "implemented": True, "locked": False, "pinned": False},
    {"id": "continue", "loc": 31156, "implemented": True, "locked": False, "pinned": False},
    {"id": "favourites", "loc": 31006, "implemented": True, "locked": False, "pinned": False},
    {"id": "addons", "loc": 31157, "implemented": True, "locked": False, "pinned": False},
    # Unimplemented Full Kodi sections (hidden & non-activatable until MS-13.6A..D)
    {"id": "music", "loc": 31192, "implemented": False, "locked": False, "pinned": False},
    {"id": "pics", "loc": 31193, "implemented": False, "locked": False, "pinned": False},
    {"id": "livetv", "loc": 31194, "implemented": False, "locked": False, "pinned": False},
    {"id": "radio", "loc": 31195, "implemented": False, "locked": False, "pinned": False},
    {"id": "musicvideos", "loc": 31196, "implemented": False, "locked": False, "pinned": False},
    {"id": "files", "loc": 31197, "implemented": False, "locked": False, "pinned": False},
    {"id": "games", "loc": 31198, "implemented": False, "locked": False, "pinned": False},
    {"id": "programs", "loc": 31199, "implemented": False, "locked": False, "pinned": False},
    # Pinned bottom sections (always visible)
    {"id": "settings", "loc": 31007, "implemented": True, "locked": True, "pinned": True},
    {"id": "quit", "loc": 31008, "implemented": True, "locked": True, "pinned": True},
]

DEFAULT_SIDEBAR_SLOTS = [s["id"] for s in SIDEBAR_REGISTRY if s["implemented"] and not s["pinned"]]
IMPLEMENTED_SIDEBAR_IDS = set(DEFAULT_SIDEBAR_SLOTS)


def rpc(method, params=None):
    payload = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        payload["params"] = params
    raw = xbmc.executeJSONRPC(json.dumps(payload))
    try:
        return json.loads(raw)
    except Exception:
        return {}


def parse_args():
    args = {}
    for item in sys.argv[1:]:
        if "=" in item:
            k, v = item.split("=", 1)
            args[k.strip()] = v.strip()
    return args


def notify(title, msg):
    xbmcgui.Dialog().notification(title, msg, xbmcgui.NOTIFICATION_INFO, 2200, False)


def _clamp01(x):
    return max(0.0, min(1.0, x))


def _rgb_to_hex(r, g, b):
    return f"{int(round(_clamp01(r) * 255)):02x}{int(round(_clamp01(g) * 255)):02x}{int(round(_clamp01(b) * 255)):02x}"


def _hex_to_rgb(h):
    h = h.strip().lstrip("#").lower()
    if len(h) == 8:
        h = h[2:]
    if not re.fullmatch(r"[0-9a-f]{6}", h):
        return None
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def _rel_lum(r, g, b):
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _derive_palette(hex6):
    """Derive harmonious WCAG-safe Kodi theme tokens from any 6-digit HEX color."""
    rgb = _hex_to_rgb(hex6)
    if not rgb:
        rgb = (0.145, 0.388, 0.922)
    h, l, s = colorsys.rgb_to_hls(*rgb)
    # Base accent: keep rich saturation, legible luminance (0.38..0.62)
    l_acc = max(0.36, min(0.68, l))
    acc_rgb = colorsys.hls_to_rgb(h, l_acc, s)
    # Light/focus token: ensure >= 5.5:1 contrast against pure black #000000 (lum >= 0.24)
    l_foc = max(0.66, min(0.86, l + 0.22))
    foc_rgb = colorsys.hls_to_rgb(h, l_foc, min(1.0, s * 0.95))
    while _rel_lum(*foc_rgb) < 0.28 and l_foc < 0.96:
        l_foc = min(0.96, l_foc + 0.04)
        foc_rgb = colorsys.hls_to_rgb(h, l_foc, s * 0.85)
    # Dark active pill background (subtle OLED tint)
    act_rgb = colorsys.hls_to_rgb(h, max(0.14, min(0.24, l * 0.38)), min(0.85, s))
    dark_rgb = colorsys.hls_to_rgb(h, max(0.28, l_acc - 0.12), s)
    sel_rgb = colorsys.hls_to_rgb(h, max(0.86, l_foc + 0.10), s * 0.65)
    prog_rgb = colorsys.hls_to_rgb(h, max(0.46, min(0.70, l_acc + 0.06)), s)

    acc_hex = _rgb_to_hex(*acc_rgb)
    foc_hex = _rgb_to_hex(*foc_rgb)
    dark_hex = _rgb_to_hex(*dark_rgb)
    act_hex = _rgb_to_hex(*act_rgb)
    sel_hex = _rgb_to_hex(*sel_rgb)
    prog_hex = _rgb_to_hex(*prog_rgb)

    return {
        "accent": "ff" + acc_hex,
        "accent_light": "ff" + foc_hex,
        "accent_dark": "ff" + dark_hex,
        "focus": "ff" + foc_hex,
        "active_bg": "ff" + act_hex,
        "selected_text": "ff" + sel_hex,
        "progress": "ff" + prog_hex,
        "progress_focus": "ff" + foc_hex,
        "glow": "ff" + acc_hex,
        "inprogress": "ff" + prog_hex,
        "glow_rgb": acc_hex,
        "accent_rgb": acc_hex,
    }


def _write_custom_theme_xml(hex6, label="Custom"):
    tok = _derive_palette(hex6)
    colors_dir = xbmcvfs.translatePath("special://skin/colors/")
    custom_path = os.path.join(colors_dir, "Custom.xml")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<colors>
    <!-- MEDIA Studio 0.9.0-beta Theme Engine — Palette: {label} (#{hex6.upper()}) -->
    <!-- Core OLED Surfaces -->
    <color name="ms_bg_base">ff000000</color>
    <color name="ms_bg_low">ff0b0b0d</color>
    <color name="ms_bg_surface">ff141417</color>
    <color name="ms_bg_high">ff1e1e22</color>
    <color name="ms_bg_highest">ff2a2a2f</color>

    <color name="ms_accent">{tok['accent']}</color>
    <color name="ms_accent_light">{tok['accent_light']}</color>
    <color name="ms_accent_dark">{tok['accent_dark']}</color>
    <color name="ms_royal_blue">{tok['accent']}</color>
    <color name="ms_focus">{tok['focus']}</color>
    <color name="ms_active_bg">{tok['active_bg']}</color>
    <color name="ms_selected_bg">{tok['active_bg']}</color>
    <color name="ms_selected_text">{tok['selected_text']}</color>
    <color name="ms_progress">{tok['progress']}</color>
    <color name="ms_progress_focus">{tok['progress_focus']}</color>
    <color name="ms_glow">{tok['glow']}</color>
    <color name="ms_inprogress_blue">{tok['inprogress']}</color>

    <color name="ms_glow_25">22{tok['glow_rgb']}</color>
    <color name="ms_glow_50">3b{tok['glow_rgb']}</color>
    <color name="ms_glow_75">55{tok['glow_rgb']}</color>
    <color name="ms_glow_100">72{tok['glow_rgb']}</color>
    <color name="ms_focus_glow">aa{tok['glow_rgb']}</color>
    <color name="ms_active_soft">55{tok['accent_rgb']}</color>

    <color name="ms_cta_bg">ffffffff</color>
    <color name="ms_cta_fg">ff090b10</color>

    <color name="ms_watched_green">ff22c55e</color>
    <color name="ms_warning">fffbbf24</color>
    <color name="ms_error">fff87171</color>

    <color name="ms_text_primary">ffffffff</color>
    <color name="ms_text_secondary">ffd2d8e4</color>
    <color name="ms_text_muted">ff8d96ab</color>
    <color name="ms_text_disabled">52ffffff</color>

    <color name="ms_divider">22ffffff</color>
    <color name="ms_outline">ff5c657a</color>
    <color name="ms_outline_variant">26ffffff</color>

    <color name="ms_scrim_strong">d9000000</color>
    <color name="ms_scrim_mid">99000000</color>
    <color name="ms_scrim_soft">55000000</color>
    <color name="ms_transparent">00000000</color>
</colors>
"""
    tmp_path = custom_path + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(xml)
        os.replace(tmp_path, custom_path)
    except OSError as exc:
        xbmc.log(f"[MEDIA Studio] Failed writing Custom.xml: {exc}", xbmc.LOGERROR)
        notify("Theme Engine", loc(31499, "Unable to save Custom.xml"))
    return tok


def _apply_kodi_color_theme(theme_file_id):
    # Close Theme Picker dialog cleanly before Kodi triggers skin color reload (prevents orphaned modal teardown!)
    xbmc.executebuiltin("Dialog.Close(1116)")
    xbmc.sleep(150)
    kodi_val = "SKINDEFAULT" if theme_file_id in ("defaults", "SKINDEFAULT", "") else theme_file_id
    if kodi_val == "Custom":
        rpc("Settings.SetSettingValue", {"setting": "lookandfeel.skincolors", "value": "SKINDEFAULT"})
        xbmc.sleep(250)
    rpc("Settings.SetSettingValue", {"setting": "lookandfeel.skincolors", "value": kodi_val})


def action_set_theme(args):
    tid = args.get("theme", "defaults")
    if tid in PRESET_THEMES:
        label, hex6 = PRESET_THEMES[tid]
        _apply_kodi_color_theme(tid)
        xbmc.executebuiltin(f"Skin.SetString(ms_theme_id,{tid})")
        xbmc.executebuiltin(f"Skin.SetString(ms_theme_name,{label})")
        xbmc.executebuiltin(f"Skin.SetString(ms_theme_hex,#{hex6})")
        notify("Theme Engine", f"{loc(31500, 'Active palette:')} {label}")
    elif tid == "custom":
        hex_in = args.get("hex", "").strip()
        if not hex_in:
            action_color_picker(args)
            return
        clean = hex_in.lstrip("#").upper()
        if not re.fullmatch(r"[0-9A-F]{6}", clean):
            notify("Theme Engine", loc(31502, "Invalid HEX format (use #RRGGBB)"))
            return
        _write_custom_theme_xml(clean, label=f"Custom #{clean}")
        _apply_kodi_color_theme("Custom")
        xbmc.executebuiltin("Skin.SetString(ms_theme_id,Custom)")
        xbmc.executebuiltin(f"Skin.SetString(ms_theme_name,Custom (#{clean}))")
        xbmc.executebuiltin(f"Skin.SetString(ms_theme_hex,#{clean})")
        notify("Theme Engine", f"{loc(31503, 'Custom colour applied:')} #{clean}")


def action_color_picker(args):
    """Open Visual Color Picker (MS-13.5M.4); apply selected preset or custom HSL color only on confirm."""
    import ms_color_picker
    from_tp = args.get("from_theme_picker", "0") == "1"
    win = xbmcgui.Window(10000)
    if from_tp:
        init_tid = win.getProperty("ms_preview_id") or xbmc.getInfoLabel("Skin.String(ms_theme_id)") or "defaults"
        init_hex = win.getProperty("ms_preview_hex") or xbmc.getInfoLabel("Skin.String(ms_theme_hex)") or "#2563EB"
    else:
        init_tid = xbmc.getInfoLabel("Skin.String(ms_theme_id)") or "defaults"
        init_hex = xbmc.getInfoLabel("Skin.String(ms_theme_hex)") or "#2563EB"
    res = ms_color_picker.open_visual_color_picker(initial_theme=init_tid, initial_hex=init_hex)
    if not res:
        return
    chosen_theme = res.get("theme", "Custom")
    chosen_hex = (res.get("hex", "2563EB") or "2563EB").lstrip("#").upper()
    if chosen_theme in PRESET_THEMES:
        action_set_theme({"theme": chosen_theme})
    else:
        action_set_theme({"theme": "custom", "hex": chosen_hex})


def action_theme_preview_init(_args):
    win = xbmcgui.Window(10000)
    tid = xbmc.getInfoLabel("Skin.String(ms_theme_id)") or "defaults"
    name = xbmc.getInfoLabel("Skin.String(ms_theme_name)") or "Royal Blue"
    hx = (xbmc.getInfoLabel("Skin.String(ms_theme_hex)") or "#2563EB").lstrip("#").upper()
    glow = xbmc.getInfoLabel("Skin.String(ms_glow_intensity)") or "50"
    win.setProperty("ms_preview_id", tid)
    win.setProperty("ms_preview_name", name)
    win.setProperty("ms_preview_hex", f"#{hx}")
    win.setProperty("ms_preview_accent", f"ff{hx}")
    alpha_map = {"0": "00", "25": "22", "50": "44", "75": "60", "100": "80"}
    win.setProperty("ms_preview_glow", f"{alpha_map.get(glow, '44')}{hx}")
    win.setProperty("ms_preview_glow_level", glow)
    win.setProperty("ms_preview_glow_lbl", f"{glow}%")


def action_preview_theme(args):
    win = xbmcgui.Window(10000)
    tid = args.get("theme", "defaults")
    if tid in PRESET_THEMES:
        label, hex6 = PRESET_THEMES[tid]
        win.setProperty("ms_preview_id", tid)
        win.setProperty("ms_preview_name", label)
        win.setProperty("ms_preview_hex", f"#{hex6}")
        win.setProperty("ms_preview_accent", f"ff{hex6}")
    elif tid == "custom":
        hex_in = args.get("hex", "").strip()
        if not hex_in:
            cur = win.getProperty("ms_preview_hex") or "#2563EB"
            kb = xbmcgui.Dialog().input(loc(31501, "Enter HEX colour (#RRGGBB)"), defaultt=cur, type=xbmcgui.INPUT_ALPHANUM)
            if not kb:
                return
            hex_in = kb.strip()
        clean = hex_in.lstrip("#").upper()
        if not re.fullmatch(r"[0-9A-F]{6}", clean):
            notify("Theme Engine", loc(31502, "Invalid HEX format (use #RRGGBB)"))
            return
        win.setProperty("ms_preview_id", "custom")
        win.setProperty("ms_preview_name", f"Custom (#{clean})")
        win.setProperty("ms_preview_hex", f"#{clean}")
        win.setProperty("ms_preview_accent", f"ff{clean}")
    hx = (win.getProperty("ms_preview_hex") or "#2563EB").lstrip("#").upper()
    glow = win.getProperty("ms_preview_glow_level") or "50"
    alpha_map = {"0": "00", "25": "22", "50": "44", "75": "60", "100": "80"}
    win.setProperty("ms_preview_glow", f"{alpha_map.get(glow, '44')}{hx}")


def action_preview_glow(args):
    win = xbmcgui.Window(10000)
    val = args.get("level", "50")
    if val not in ("0", "25", "50", "75", "100"):
        val = "50"
    hx = (win.getProperty("ms_preview_hex") or "#2563EB").lstrip("#").upper()
    alpha_map = {"0": "00", "25": "22", "50": "44", "75": "60", "100": "80"}
    win.setProperty("ms_preview_glow_level", val)
    win.setProperty("ms_preview_glow_lbl", f"{val}%")
    win.setProperty("ms_preview_glow", f"{alpha_map.get(val, '44')}{hx}")


def action_apply_preview_theme(_args):
    win = xbmcgui.Window(10000)
    tid = win.getProperty("ms_preview_id") or "defaults"
    hx = (win.getProperty("ms_preview_hex") or "#2563EB").lstrip("#").upper()
    glow = win.getProperty("ms_preview_glow_level") or "50"
    action_set_glow_intensity({"level": glow})
    if tid == "custom":
        action_set_theme({"theme": "custom", "hex": hx})
    else:
        action_set_theme({"theme": tid})


def action_cancel_preview_theme(_args):
    win = xbmcgui.Window(10000)
    for k in ("ms_preview_id", "ms_preview_name", "ms_preview_hex", "ms_preview_accent", "ms_preview_glow", "ms_preview_glow_level", "ms_preview_glow_lbl"):
        win.clearProperty(k)
    xbmc.executebuiltin("Dialog.Close(1116)")


def action_set_glow_intensity(args):
    val = args.get("level", "50")
    if val not in ("0", "25", "50", "75", "100"):
        val = "50"
    xbmc.executebuiltin(f"Skin.SetString(ms_glow_intensity,{val})")
    if val == "0":
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_ambient)")
        xbmc.executebuiltin("Skin.SetBool(ms_ambient_off)")
    else:
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_ambient)")
        xbmc.executebuiltin("Skin.Reset(ms_ambient_off)")
    notify("Ambient Glow 2.0", f"{loc(31504, 'Intensity:')} {val}%")


def _sample_image_dominant_hex(path):
    """Fast, memory-safe dominant color sampler with optional PIL and pure-Python PNG/JPEG fallback."""
    real_path = xbmcvfs.translatePath(path) if path.startswith("special://") else path
    if not real_path or not os.path.isfile(real_path):
        return None
    try:
        from PIL import Image
        with Image.open(real_path) as im:
            im = im.convert("RGB").resize((24, 24))
            raw = im.tobytes()
            pixels = [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 3)]
        best = None
        best_score = -1.0
        for r, g, b in pixels:
            rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
            h, l, s = colorsys.rgb_to_hls(rf, gf, bf)
            if l < 0.12 or l > 0.88:
                continue
            score = s * (1.0 - abs(l - 0.5) * 1.4)
            if score > best_score:
                best_score = score
                best = (rf, gf, bf)
        if best:
            return _rgb_to_hex(*best)
    except Exception:
        pass

    # Pure-Python fallback: sample raw PNG IDAT or deterministic byte histogram for JPEG
    try:
        with open(real_path, "rb") as f:
            head = f.read(65536)
        if head.startswith(b"\x89PNG"):
            # Parse IHDR + first IDAT chunk for average RGB
            idx = 8
            w = h = 0
            ctype = 2
            idat = bytearray()
            while idx + 8 <= len(head):
                ln = struct.unpack(">I", head[idx:idx + 4])[0]
                tag = head[idx + 4:idx + 8]
                data = head[idx + 8:idx + 8 + ln]
                if tag == b"IHDR" and len(data) >= 10:
                    w, h = struct.unpack(">II", data[:8])
                    ctype = data[9]
                elif tag == b"IDAT":
                    idat.extend(data)
                idx += 12 + ln
            if w > 0 and h > 0 and idat and ctype in (2, 6):
                raw = zlib.decompress(bytes(idat))
                bpp = 3 if ctype == 2 else 4
                stride = w * bpp + 1
                step = max(1, (h // 16))
                r_s = g_s = b_s = cnt = 0
                for row in range(0, min(h, len(raw) // stride), step):
                    base = row * stride + 1
                    for col in range(0, w, max(1, w // 16)):
                        off = base + col * bpp
                        if off + 3 <= len(raw):
                            r_s += raw[off]
                            g_s += raw[off + 1]
                            b_s += raw[off + 2]
                            cnt += 1
                if cnt > 0:
                    return _rgb_to_hex(r_s / (cnt * 255.0), g_s / (cnt * 255.0), b_s / (cnt * 255.0))
    except Exception:
        pass
    return None


def action_extract_ambient(args):
    """Extract and cache dominant artwork color (LRU 300 entries in addon_data)."""
    img_path = args.get("image", "")
    if not img_path:
        return
    data_dir = xbmcvfs.translatePath("special://profile/addon_data/skin.mediastudio/")
    os.makedirs(data_dir, exist_ok=True)
    cache_file = os.path.join(data_dir, "ambient_cache.json")
    cache = {}
    if os.path.isfile(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    cache = loaded
        except Exception:
            cache = {}

    hex6 = cache.get(img_path)
    cache_dirty = False
    if hex6:
        # True LRU promotion on hit
        cache[img_path] = cache.pop(img_path)
        cache_dirty = True
    else:
        hex6 = _sample_image_dominant_hex(img_path)
        if hex6:
            cache[img_path] = hex6
            cache_dirty = True
    if cache_dirty:
        if len(cache) > 300:
            for k in list(cache.keys())[:len(cache) - 300]:
                cache.pop(k, None)
        try:
            tmp_cache = cache_file + ".tmp"
            with open(tmp_cache, "w", encoding="utf-8") as f:
                json.dump(cache, f)
            os.replace(tmp_cache, cache_file)
        except OSError:
            pass
    if hex6:
        # Ensure vibrant, dark-OLED-friendly saturation
        tok = _derive_palette(hex6)
        xbmcgui.Window(10000).setProperty("ms_ambient_dyn_color", "55" + tok["glow_rgb"])
        xbmcgui.Window(10000).setProperty("ms_ambient_dyn_hex", "#" + tok["glow_rgb"].upper())
        if args.get("apply_theme") == "1":
            _write_custom_theme_xml(tok["glow_rgb"], label="Artwork Dynamic")
            _apply_kodi_color_theme("Custom")
            xbmc.executebuiltin("Skin.SetString(ms_theme_id,Custom)")
            xbmc.executebuiltin(f"Skin.SetString(ms_theme_name,Artwork (#{tok['glow_rgb'].upper()}))")
            xbmc.executebuiltin(f"Skin.SetString(ms_theme_hex,#{tok['glow_rgb'].upper()})")
            notify("Ambient Glow 2.0", f"{loc(31505, 'Dynamic accent extracted:')} #{tok['glow_rgb'].upper()}")


def _src_map():
    return {s[0]: s for s in HOME_SOURCES}


def _src_title(src_key):
    smap = _src_map()
    if src_key in smap:
        return loc(smap[src_key][1])
    return loc(31526, "Custom Widget")


def _ensure_home_slots():
    smap = _src_map()
    for i, default_key in enumerate(DEFAULT_HOME_SLOTS, start=1):
        cur = xbmc.getInfoLabel(f"Skin.String(ms_h{i}_src)")
        cur_title = xbmc.getInfoLabel(f"Skin.String(ms_h{i}_title)").strip()
        if not cur or (cur not in ("custom", "picker") and cur not in smap):
            k, _loc_id, path, target, layout = smap[default_key]
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_src,{k})")
            xbmc.executebuiltin(f"Skin.Reset(ms_h{i}_title)")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_path,{path})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_target,{target})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_layout,{layout})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_limit,15)")
        elif cur not in ("custom", "picker") and cur_title in LEGACY_IT_HOME_TITLES:
            xbmc.executebuiltin(f"Skin.Reset(ms_h{i}_title)")


def _read_slot(idx):
    smap = _src_map()
    k = xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_src)")
    if k in ("custom", "picker"):
        d_title = loc(31526, "Custom Widget")
        d_path = xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_path)") or "addons://sources/video/"
        d_target = "videos"
        d_layout = "poster"
    elif not k or k not in smap:
        k = DEFAULT_HOME_SLOTS[idx - 1]
        _, d_loc, d_path, d_target, d_layout = smap[k]
        d_title = loc(d_loc)
    else:
        _, d_loc, d_path, d_target, d_layout = smap[k]
        d_title = loc(d_loc)
    raw_title = xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_title)").strip()
    if k not in ("custom", "picker") and raw_title in LEGACY_IT_HOME_TITLES:
        raw_title = ""
    return {
        "src": k,
        "title": raw_title,
        "display_title": raw_title or d_title,
        "path": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_path)") or d_path,
        "target": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_target)") or d_target,
        "layout": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_layout)") or d_layout,
        "limit": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_limit)") or "15",
        "sortby": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_sortby)") or "none",
        "sortorder": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_sortorder)") or "ascending",
        "hidden": xbmc.getCondVisibility(f"Skin.HasSetting(ms_h{idx}_hide)"),
    }


def _parse_slot(args):
    try:
        slot = int(args.get("slot", "0"))
    except (ValueError, TypeError):
        return 0
    return slot if 1 <= slot <= 8 else 0


def _sanitize_builtin_str(val):
    return str(val).replace(",", " ").replace("(", " ").replace(")", " ").replace('"', "").strip()


def _write_slot(idx, data):
    raw_title = _sanitize_builtin_str(data.get("title", ""))
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_src,{data['src']})")
    if raw_title:
        xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_title,{raw_title})")
    else:
        xbmc.executebuiltin(f"Skin.Reset(ms_h{idx}_title)")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_path,{data['path']})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_target,{data.get('target', 'videos')})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_layout,{data.get('layout', 'poster')})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_limit,{data.get('limit', '15')})")
    sortby = (data.get("sortby") or "none").strip().lower()
    sortorder = (data.get("sortorder") or "ascending").strip().lower()
    if sortby and sortby != "none":
        xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_sortby,{sortby})")
        xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_sortorder,{sortorder})")
    else:
        xbmc.executebuiltin(f"Skin.Reset(ms_h{idx}_sortby)")
        xbmc.executebuiltin(f"Skin.Reset(ms_h{idx}_sortorder)")
    if data.get("hidden"):
        xbmc.executebuiltin(f"Skin.SetBool(ms_h{idx}_hide)")
    else:
        xbmc.executebuiltin(f"Skin.Reset(ms_h{idx}_hide)")
    # Clear any stale addon-disabled flag on Home window and bump layout visibility so new layout containers load immediately
    try:
        hw = xbmcgui.Window(10000)
        hw.clearProperty(f"ms_h{idx}_addon_off")
        hw.setProperty("ms_h_bump", str(time.time()))
    except Exception:
        pass


def action_home_move(args):
    slot = _parse_slot(args)
    direction = args.get("dir", "up")
    other = slot - 1 if direction == "up" else slot + 1
    if not (1 <= slot <= 8 and 1 <= other <= 8):
        return
    a = _read_slot(slot)
    b = _read_slot(other)
    _write_slot(slot, b)
    _write_slot(other, a)
    col = 2 if direction == "up" else 3
    xbmc.executebuiltin(f"SetFocus(117{other}{col})")
    notify(loc(31001, "Home"), f"{loc(31382, 'Row')} '{a['display_title']}' {loc(31506, 'moved to position')} {other}")


def action_home_cycle_source(args):
    slot = _parse_slot(args)
    if not slot:
        return
    cur = _read_slot(slot)
    options = [loc(s[1]) for s in HOME_SOURCES] + [loc(31524, "Custom source (plugin:// or playlist path)…")]
    sel = xbmcgui.Dialog().select(f"{loc(31523, 'Select Row Source')} ({loc(31382, 'Row')} {slot})", options)
    if sel < 0:
        return
    if sel < len(HOME_SOURCES):
        k, loc_id, path, target, layout = HOME_SOURCES[sel]
        cur.update({"src": k, "title": "", "path": path, "target": target, "layout": layout})
        _write_slot(slot, cur)
        notify(loc(31001, "Home"), f"{loc(31382, 'Row')} {slot}: {loc(loc_id)}")
    else:
        default_p = cur["path"] if cur["src"] == "custom" else "plugin://"
        custom_path = xbmcgui.Dialog().input(loc(31525, "Enter widget path (e.g. plugin://… or special://…)"), defaultt=default_p, type=xbmcgui.INPUT_ALPHANUM)
        if not custom_path or not custom_path.strip():
            return
        custom_path = custom_path.strip()
        default_lbl = cur["display_title"] if cur["src"] == "custom" else loc(31526, "Custom Widget")
        custom_title = xbmcgui.Dialog().input(f"{loc(31507, 'Custom title for Row')} {slot}", defaultt=default_lbl, type=xbmcgui.INPUT_ALPHANUM)
        title_clean = _sanitize_builtin_str(custom_title) or loc(31526, "Custom Widget")
        cur.update({"src": "custom", "title": title_clean, "path": custom_path, "target": "videos"})
        _write_slot(slot, cur)
        notify(loc(31001, "Home"), f"{loc(31382, 'Row')} {slot}: {title_clean}")


def action_home_cycle_layout(args):
    slot = _parse_slot(args)
    if not slot:
        return
    cur = _read_slot(slot)
    order = ("poster", "landscape", "square")
    cur_lay = cur.get("layout", "poster")
    nxt = order[(order.index(cur_lay) + 1) % len(order)] if cur_lay in order else "poster"
    cur["layout"] = nxt
    _write_slot(slot, cur)
    lbl = loc(31591, "Poster (2:3)") if nxt == "poster" else (loc(31592, "Landscape (16:9)") if nxt == "landscape" else loc(31593, "Square (1:1)"))
    notify(loc(31001, "Home"), f"{loc(31382, 'Row')} {slot}: {lbl}")


def action_widget_picker(args, start_in_config=False):
    """MS-13.5M.3: Open Visual Widget Source Picker (Screen A -> Screen B) for a Home slot."""
    slot = _parse_slot(args)
    if not slot:
        return
    cur = _read_slot(slot)
    import ms_widget_picker
    updated = ms_widget_picker.run_widget_picker_flow(slot, cur, start_in_config=start_in_config)
    if not updated:
        return
    _write_slot(slot, updated)
    title_out = updated.get("title") or updated.get("display_title") or loc(31526, "Custom Widget")
    notify(loc(31001, "Home"), f"{loc(31382, 'Row')} {slot}: {title_out}")


def action_home_rename(args):
    slot = _parse_slot(args)
    if not slot:
        return
    cur = _read_slot(slot)
    kb = xbmcgui.Dialog().input(f"{loc(31507, 'Custom title for Row')} {slot}", defaultt=cur["display_title"], type=xbmcgui.INPUT_ALPHANUM)
    if kb:
        cur["title"] = _sanitize_builtin_str(kb)
        if cur["title"]:
            _write_slot(slot, cur)
            notify(loc(31001, "Home"), f"{loc(31382, 'Row')} {slot} {loc(31508, 'renamed:')} {cur['title']}")


def action_home_reset(args):
    smap = _src_map()
    for i, key in enumerate(DEFAULT_HOME_SLOTS, start=1):
        k, _loc_id, path, target, layout = smap[key]
        _write_slot(i, {"src": k, "title": "", "path": path, "target": target, "layout": layout, "limit": "15", "sortby": "none", "sortorder": "ascending", "hidden": False})
    notify(loc(31001, "Home"), loc(31509, "All 8 Home rows restored to defaults"))


def _sb_slot_count():
    return len(DEFAULT_SIDEBAR_SLOTS)


def _sb_read_all():
    """Read current active sidebar slots, sanitizing unimplemented or duplicate IDs."""
    seen = set()
    slots = []
    n = _sb_slot_count()
    for i in range(1, n + 1):
        sid = (xbmc.getInfoLabel(f"Skin.String(ms_sb{i}_id)") or "").strip().lower()
        hidden = xbmc.getCondVisibility(f"Skin.HasSetting(ms_sb{i}_hide)")
        if sid not in IMPLEMENTED_SIDEBAR_IDS or sid in seen:
            sid = ""
        if sid:
            seen.add(sid)
            slots.append({"id": sid, "hidden": False if sid == "home" else hidden})
        else:
            slots.append(None)
    missing = [d for d in DEFAULT_SIDEBAR_SLOTS if d not in seen]
    mi = 0
    for idx in range(n):
        if slots[idx] is None:
            sid = missing[mi]
            mi += 1
            slots[idx] = {"id": sid, "hidden": False}
    return slots


def _sb_write_all(slots):
    vis_idx = 0
    positions = {}
    for i, item in enumerate(slots, start=1):
        sid = item["id"]
        hidden = False if sid == "home" else bool(item["hidden"])
        xbmc.executebuiltin(f"Skin.SetString(ms_sb{i}_id,{sid})")
        if hidden:
            xbmc.executebuiltin(f"Skin.SetBool(ms_sb{i}_hide)")
            positions[sid] = "0"
        else:
            xbmc.executebuiltin(f"Skin.Reset(ms_sb{i}_hide)")
            positions[sid] = str(vis_idx)
            vis_idx += 1
    for sid, pos in positions.items():
        xbmc.executebuiltin(f"Skin.SetString(ms_sb_pos_{sid},{pos})")


def _sb_label(sid):
    for entry in SIDEBAR_REGISTRY:
        if entry["id"] == sid:
            return xbmc.getLocalizedString(entry["loc"]) or sid.capitalize()
    return sid.capitalize()


def action_sidebar_init(_args):
    slots = _sb_read_all()
    _sb_write_all(slots)


def action_sidebar_toggle(args):
    slot = _parse_slot(args)
    n = _sb_slot_count()
    if not (1 <= slot <= n):
        return
    slots = _sb_read_all()
    item = slots[slot - 1]
    if item["id"] == "home":
        notify("Sidebar", f"{_sb_label('home')} resta sempre visibile")
        return
    item["hidden"] = not item["hidden"]
    _sb_write_all(slots)
    state = "nascosta" if item["hidden"] else "visibile"
    notify("Sidebar", f"{_sb_label(item['id'])}: {state}")


def action_sidebar_move(args):
    slot = _parse_slot(args)
    n = _sb_slot_count()
    direction = args.get("dir", "up")
    other = slot - 1 if direction == "up" else slot + 1
    if not (1 <= slot <= n and 1 <= other <= n):
        return
    slots = _sb_read_all()
    moved = slots[slot - 1]
    slots[slot - 1], slots[other - 1] = slots[other - 1], slots[slot - 1]
    _sb_write_all(slots)
    col = 2 if direction == "up" else 3
    xbmc.executebuiltin(f"SetFocus(118{other}{col})")
    notify("Sidebar", f"{_sb_label(moved['id'])} spostata in posizione {other}")


def action_sidebar_reset(_args):
    slots = [{"id": sid, "hidden": False} for sid in DEFAULT_SIDEBAR_SLOTS]
    _sb_write_all(slots)
    notify("Sidebar", loc(31510, "Sidebar order and visibility restored to defaults"))


def action_toggle_watched(args):
    dbtype = args.get("dbtype", "").lower()
    dbid_s = args.get("dbid", "")
    season_s = args.get("season", "")
    if not dbid_s.isdigit():
        xbmc.executebuiltin("Action(ToggleWatched)")
        return
    dbid = int(dbid_s)
    marked_watched = True

    if dbtype == "movie":
        cur = rpc("VideoLibrary.GetMovieDetails", {"movieid": dbid, "properties": ["playcount", "title"]}).get("result", {}).get("moviedetails", {})
        if not cur:
            return
        new_pc = 0 if int(cur.get("playcount", 0)) > 0 else 1
        marked_watched = new_pc > 0
        rpc("VideoLibrary.SetMovieDetails", {"movieid": dbid, "playcount": new_pc, "resume": {"position": 0, "total": 0}})
    elif dbtype == "episode":
        cur = rpc("VideoLibrary.GetEpisodeDetails", {"episodeid": dbid, "properties": ["playcount", "title"]}).get("result", {}).get("episodedetails", {})
        if not cur:
            return
        new_pc = 0 if int(cur.get("playcount", 0)) > 0 else 1
        marked_watched = new_pc > 0
        rpc("VideoLibrary.SetEpisodeDetails", {"episodeid": dbid, "playcount": new_pc, "resume": {"position": 0, "total": 0}})
    elif dbtype == "tvshow":
        eps = rpc("VideoLibrary.GetEpisodes", {"tvshowid": dbid, "properties": ["playcount"]}).get("result", {}).get("episodes", [])
        any_unwatched = any(int(e.get("playcount", 0)) == 0 for e in eps)
        new_pc = 1 if any_unwatched else 0
        marked_watched = new_pc > 0
        if eps:
            batch = [
                {"jsonrpc": "2.0", "id": i + 1, "method": "VideoLibrary.SetEpisodeDetails",
                 "params": {"episodeid": e["episodeid"], "playcount": new_pc, "resume": {"position": 0, "total": 0}}}
                for i, e in enumerate(eps)
            ]
            xbmc.executeJSONRPC(json.dumps(batch))
    elif dbtype == "season" and season_s.lstrip("-").isdigit():
        eps = rpc("VideoLibrary.GetEpisodes", {"tvshowid": dbid, "season": int(season_s), "properties": ["playcount"]}).get("result", {}).get("episodes", [])
        any_unwatched = any(int(e.get("playcount", 0)) == 0 for e in eps)
        new_pc = 1 if any_unwatched else 0
        marked_watched = new_pc > 0
        if eps:
            batch = [
                {"jsonrpc": "2.0", "id": i + 1, "method": "VideoLibrary.SetEpisodeDetails",
                 "params": {"episodeid": e["episodeid"], "playcount": new_pc, "resume": {"position": 0, "total": 0}}}
                for i, e in enumerate(eps)
            ]
            xbmc.executeJSONRPC(json.dumps(batch))
    else:
        xbmc.executebuiltin("Action(ToggleWatched)")
        return

    xbmcgui.Window(10000).setProperty("ms_info_watch_state", "watched" if marked_watched else "unwatched")
    xbmc.executebuiltin("Container.Refresh")
    notify("MEDIA Studio", loc(31511, "Marked as watched") if marked_watched else loc(31512, "Marked as unwatched"))


def action_open_rating(args):
    win = xbmcgui.Window(10000)
    dbtype = args.get("dbtype", "").lower()
    dbid = args.get("dbid", "")
    title = ""
    cur_rate = "0"
    if dbid.isdigit():
        iid = int(dbid)
        if dbtype == "movie":
            d = rpc("VideoLibrary.GetMovieDetails", {"movieid": iid, "properties": ["userrating", "title"]}).get("result", {}).get("moviedetails", {})
            cur_rate = str(int(d.get("userrating", 0)))
            title = d.get("title", "")
        elif dbtype == "tvshow":
            d = rpc("VideoLibrary.GetTVShowDetails", {"tvshowid": iid, "properties": ["userrating", "title"]}).get("result", {}).get("tvshowdetails", {})
            cur_rate = str(int(d.get("userrating", 0)))
            title = d.get("title", "")
        elif dbtype == "episode":
            d = rpc("VideoLibrary.GetEpisodeDetails", {"episodeid": iid, "properties": ["userrating", "title"]}).get("result", {}).get("episodedetails", {})
            cur_rate = str(int(d.get("userrating", 0)))
            title = d.get("title", "")
    title = title or args.get("title", "")
    win.setProperty("ms_rate_dbtype", dbtype)
    win.setProperty("ms_rate_dbid", dbid)
    win.setProperty("ms_rate_title", title)
    win.setProperty("ms_rate_current", cur_rate)
    win.setProperty("ms_rate_selected", cur_rate if cur_rate != "0" else "8")
    xbmc.executebuiltin("ActivateWindow(1115)")


def action_save_rating(args):
    win = xbmcgui.Window(10000)
    dbtype = args.get("dbtype") or win.getProperty("ms_rate_dbtype")
    dbid_s = args.get("dbid") or win.getProperty("ms_rate_dbid")
    rating_s = args.get("rating") or win.getProperty("ms_rate_selected") or "0"
    try:
        rating = max(0, min(10, int(rating_s)))
    except Exception:
        rating = 0
    if dbid_s and dbid_s.isdigit():
        dbid = int(dbid_s)
        if dbtype == "movie":
            rpc("VideoLibrary.SetMovieDetails", {"movieid": dbid, "userrating": rating})
        elif dbtype == "tvshow":
            rpc("VideoLibrary.SetTVShowDetails", {"tvshowid": dbid, "userrating": rating})
        elif dbtype == "episode":
            rpc("VideoLibrary.SetEpisodeDetails", {"episodeid": dbid, "userrating": rating})
        win.setProperty("ms_rate_current", str(rating))
        xbmc.executebuiltin("Dialog.Close(1115)")
        xbmc.executebuiltin("Container.Refresh")
        if rating > 0:
            notify(loc(31231, "My Rating"), f"{loc(31513, 'Rating saved:')} {rating}/10")
        else:
            notify(loc(31231, "My Rating"), loc(31514, "Rating removed"))
    else:
        xbmc.executebuiltin("Dialog.Close(1115)")


def action_toggle_fav(args):
    dbtype = args.get("dbtype", "").lower()
    dbid_s = args.get("dbid", "")
    thumb = args.get("thumb", "")
    title = args.get("title", "")
    if not dbid_s.isdigit():
        return
    iid = int(dbid_s)
    if dbtype == "tvshow":
        d = rpc("VideoLibrary.GetTVShowDetails", {"tvshowid": iid, "properties": ["title"]}).get("result", {}).get("tvshowdetails", {})
        title = d.get("title", "") or title
        res = rpc("Favourites.AddFavourite", {
            "title": title,
            "type": "window",
            "window": "videos",
            "windowparameter": f"videodb://tvshows/titles/{iid}/",
            "thumbnail": thumb,
        })
    elif dbtype == "movie":
        d = rpc("VideoLibrary.GetMovieDetails", {"movieid": iid, "properties": ["title", "file"]}).get("result", {}).get("moviedetails", {})
        title = d.get("title", "") or title
        fpath = d.get("file", "")
        if not fpath:
            return
        res = rpc("Favourites.AddFavourite", {"title": title, "type": "media", "path": fpath, "thumbnail": thumb})
    elif dbtype == "episode":
        d = rpc("VideoLibrary.GetEpisodeDetails", {"episodeid": iid, "properties": ["title", "file"]}).get("result", {}).get("episodedetails", {})
        title = d.get("title", "") or title
        fpath = d.get("file", "")
        if not fpath:
            return
        res = rpc("Favourites.AddFavourite", {"title": title, "type": "media", "path": fpath, "thumbnail": thumb})
    else:
        return
    if res.get("result") == "OK":
        notify(loc(31006, "Favourites"), f"{loc(31515, 'Updated:')} {title}")


def action_set_direct_play(args):
    if not xbmcgui.Dialog().yesno(loc(31521, "Kodi Global Setting"), loc(31522)):
        return
    enabled = args.get("enabled")
    mode = args.get("mode", "direct")
    is_direct = (enabled == "1") if enabled is not None else (mode == "direct")
    if is_direct:
        rpc("Settings.SetSettingValue", {"setting": "myvideos.selectaction", "value": 8})
        rpc("Settings.SetSettingValue", {"setting": "myvideos.playaction", "value": 2})
        xbmc.executebuiltin("Skin.Reset(ms_ok_opens_info)")
        notify(loc(31362, "Playback & OSD"), loc(31516, "OK starts / resumes playback directly"))
    else:
        rpc("Settings.SetSettingValue", {"setting": "myvideos.selectaction", "value": 3})
        rpc("Settings.SetSettingValue", {"setting": "myvideos.playaction", "value": 2})
        xbmc.executebuiltin("Skin.SetBool(ms_ok_opens_info)")
        notify(loc(31362, "Playback & OSD"), loc(31517, "OK opens the Details screen"))


def action_set_profile(args):
    prof = args.get("profile", "balanced").lower()
    is_cinematic = prof in ("premium", "cinematic")
    stored_prof = "cinematic" if is_cinematic else prof
    xbmc.executebuiltin(f"Skin.SetString(ms_perf_profile,{stored_prof})")
    if prof == "light":
        xbmc.executebuiltin("Skin.SetBool(ms_perf_light)")
        xbmc.executebuiltin("Skin.Reset(ms_perf_premium)")
        xbmc.executebuiltin("Skin.SetBool(ms_ambient_off)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_focus)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_ambient)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_transitions)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_micro)")
        xbmc.executebuiltin("Skin.SetString(ms_glow_intensity,0)")
        disp = "Light"
    elif is_cinematic:
        xbmc.executebuiltin("Skin.Reset(ms_perf_light)")
        xbmc.executebuiltin("Skin.SetBool(ms_perf_premium)")
        xbmc.executebuiltin("Skin.Reset(ms_ambient_off)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_focus)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_ambient)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_glass)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_transitions)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_micro)")
        xbmc.executebuiltin("Skin.SetString(ms_glow_intensity,75)")
        disp = loc(31447, "Cinematic")
    else:
        xbmc.executebuiltin("Skin.Reset(ms_perf_light)")
        xbmc.executebuiltin("Skin.Reset(ms_perf_premium)")
        xbmc.executebuiltin("Skin.Reset(ms_ambient_off)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_focus)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_ambient)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_glass)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_transitions)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_micro)")
        xbmc.executebuiltin("Skin.SetString(ms_glow_intensity,50)")
        disp = "Balanced"
    notify(loc(31359, "Effects & Performance"), f"{loc(31518, 'Active profile:')} {disp}")


def action_set_ep_view(args):
    mode = args.get("mode", "grid").lower()
    view_map = {"grid": "57", "cinematic": "58", "split": "53", "timeline": "56"}
    vid = view_map.get(mode, "57")
    xbmc.executebuiltin(f"Skin.SetString(ms_view_episodes,{vid})")
    xbmc.executebuiltin(f"Skin.SetString(ms_ep_view,{mode})")
    if mode == "timeline":
        xbmc.executebuiltin("Skin.SetBool(ms_ep_timeline)")
    else:
        xbmc.executebuiltin("Skin.Reset(ms_ep_timeline)")
    xbmc.executebuiltin(f"Container.SetViewMode({vid})")


def action_cycle_clearlogo(_args):
    cur = (xbmc.getInfoLabel("Skin.String(ms_clearlogo_mode)") or "auto").strip().lower()
    order = ["auto", "both", "text"]
    nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "both"
    xbmc.executebuiltin(f"Skin.SetString(ms_clearlogo_mode,{nxt})")
    labels = {"auto": loc(31465, "Automatic"), "both": loc(31464, "Logo and title"), "text": loc(31463, "Text only")}
    notify("ClearLogo", f"{loc(31519, 'Mode:')} {labels[nxt]}")


def action_cycle_sidebar_style(args):
    """Cycle or set the 3-mode Sidebar style: cinematic -> glass -> black."""
    order = ["cinematic", "glass", "black"]
    forced = (args.get("style") or "").strip().lower()
    if forced in order:
        nxt = forced
    else:
        cur = (xbmc.getInfoLabel("Skin.String(ms_sidebar_style)") or "cinematic").strip().lower()
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "glass"
    xbmc.executebuiltin(f"Skin.SetString(ms_sidebar_style,{nxt})")
    loc_map = {"cinematic": 31201, "glass": 31202, "black": 31203}
    title = xbmc.getLocalizedString(31200) or "Stile Sidebar"
    label = xbmc.getLocalizedString(loc_map[nxt]) or nxt.capitalize()
    notify(title, label)


def action_cycle_motion_level(args):
    """MS-13.5d PART C: Cycle Abyss Cinematic Motion Engine level: cinematic -> standard -> off."""
    order = ["cinematic", "standard", "off"]
    forced = (args.get("level") or "").strip().lower()
    if forced in order:
        nxt = forced
    else:
        cur = (xbmc.getInfoLabel("Skin.String(ms_motion_level)") or "cinematic").strip().lower()
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "standard"
    xbmc.executebuiltin(f"Skin.SetString(ms_motion_level,{nxt})")
    if nxt == "off":
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_transitions)")
    else:
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_transitions)")
    loc_map = {"off": 31221, "standard": 31222, "cinematic": 31223}
    notify(xbmc.getLocalizedString(31220) or "Motion Engine", xbmc.getLocalizedString(loc_map[nxt]) or nxt.capitalize())


def action_cycle_canvas_mode(_args):
    """Cycle live OLED canvas mode without reload: pure_black -> soft_dark -> auto."""
    cur = (xbmc.getInfoLabel("Skin.String(ms_canvas_mode)") or "").strip().lower()
    if not cur:
        cur = "soft_dark" if xbmc.getCondVisibility("Skin.HasSetting(ms_soft_dark)") else "pure_black"
    order = ["pure_black", "soft_dark", "auto"]
    nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "soft_dark"
    xbmc.executebuiltin(f"Skin.SetString(ms_canvas_mode,{nxt})")
    if nxt == "soft_dark":
        xbmc.executebuiltin("Skin.SetBool(ms_soft_dark)")
    else:
        xbmc.executebuiltin("Skin.Reset(ms_soft_dark)")
    win = xbmcgui.Window(10000)
    if nxt == "auto":
        import datetime
        hr = datetime.datetime.now().hour
        win.setProperty("ms_canvas_auto_soft", "1" if 7 <= hr < 19 else "0")
    else:
        win.clearProperty("ms_canvas_auto_soft")
    loc_map = {"pure_black": 31209, "soft_dark": 31210, "auto": 31211}
    notify(xbmc.getLocalizedString(31208) or "Sfondo OLED", xbmc.getLocalizedString(loc_map[nxt]) or nxt)


def _strip_sort_article(title: str, ignore_articles: bool) -> str:
    t = (title or "").strip()
    if not t or not ignore_articles:
        return t
    # Common IT/EN leading articles aligned with Kodi sorttokens
    m = re.match(r"^(?:the|a|an|il|lo|la|i|gli|le|un|uno|una)\s+(.+)$", t, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    m2 = re.match(r"^(?:l'|un')(.+)$", t, re.IGNORECASE)
    if m2:
        return m2.group(1).strip()
    return t


def _letter_bucket(raw_letter: str, fallback_title: str, ignore_articles: bool) -> str:
    """Fold Unicode accents (À->A, É->E) and classify into A-Z, 0-9 or # (symbols).
    Guards against non-alphabetic SortLetter values (e.g. '2' from Date Added) by deriving from title."""
    cleaned = _strip_sort_article(fallback_title, ignore_articles)
    title_norm = unicodedata.normalize("NFKD", cleaned) if cleaned else ""
    title_base = "".join(ch for ch in title_norm if not unicodedata.combining(ch)).strip().upper()
    title_ch = title_base[:1] if title_base else ""

    src = (raw_letter or "").strip()
    if not src or src in ("..", "*"):
        src = title_ch or "#"
    norm = unicodedata.normalize("NFKD", src)
    base = "".join(ch for ch in norm if not unicodedata.combining(ch)).strip().upper()
    ch = base[:1] if base else "#"
    # If SortLetter is a digit but the movie title starts with a letter (e.g. stale Date Added sort), trust title!
    if ("0" <= ch <= "9") and ("A" <= title_ch <= "Z"):
        ch = title_ch
    if "A" <= ch <= "Z":
        return ch
    if "0" <= ch <= "9":
        return "0-9"
    return "#"


def _next_letter(char: str) -> str:
    """Next jump.py letter(): fold Latin/Greek accents (E'->E), keep non-alpha under '#'."""
    if not char:
        return "#"
    base = unicodedata.normalize("NFKD", char)[:1]
    if not base.isalpha():
        return "#"
    return (base if base <= "\u03ff" else char).upper()


def _next_letters(chars):
    """Next jump.py letters(): preserve container order (Asc/Desc), distinct post-Z letters stay separate."""
    found = {}
    last = None
    for index, char in enumerate(chars):
        if char is None:
            continue
        key = _next_letter(char)
        if key == last:
            continue
        last = key
        if key in found:
            key = char.upper() if key != "#" else key
        found.setdefault(key, index)
    return list(found.items())


def _next_years(values, max_years: int = 27):
    """Next jump.py years(): preserve container order (Asc/Desc); group into compact 4-digit decades ('1940','1960',...) when >27 distinct years.
    Returns (entries, is_decades).
    """
    def _first(keys):
        found = {}
        for index, key in enumerate(keys):
            if key:
                found.setdefault(key, index)
        return list(found.items())

    known = []
    for v in values:
        if v is None:
            known.append(None)
        else:
            s = (v or "").strip()[:4]
            known.append(s if len(s) == 4 and s.isdigit() and int(s) > 0 else "#")
    found = _first(known)
    if len(found) > max_years:
        found = _first((k[:3] + "0") if (k and k.isdigit()) else k for k in known)
        return found, True
    return found, False


def _next_entry_of(entries, index: int, names):
    """Next jump.py entry_of(): exact name match first, else last entry starting at or before index."""
    by_name = {name: n for n, (name, _) in enumerate(entries)}
    for name in names:
        if name and name in by_name:
            return by_name[name]
    at = 0
    for n, (_, start) in enumerate(entries):
        if start <= index and start >= entries[at][1]:
            at = n
    return at


def _populate_jump_bar(force_mode: str = "", keep_toggle_focus: bool = False):
    """MS-13.5i: Next-aligned non-destructive Jump Bar.
    - Opening NEVER alters current sort automatically.
    - Title sort -> A-Z index (Asc/Desc preserved).
    - Year sort -> chronological index (Asc/Desc preserved, decades if >27 years).
    - Incompatible sort (Date Added, Rating, Duration, ...) -> shows explicit A-Z / Anno selector (CHOICE) without touching container sort!
    - Closing with Back/Left preserves sort, position & focus 100%.
    """
    NAME_SORTS = (1, 4, 7, 10, 11, 12, 28, 29, 57)
    YEAR_SORT = 16
    SLOTS = 32

    # MS-13.5M.1: Jump Bar strictly limited to compatible local library containers (never plugin:// or addons://!)
    folder_path = (xbmc.getInfoLabel("Container.FolderPath") or "").strip().lower()
    if folder_path.startswith(("plugin://", "addons://")):
        return

    cid = 52 if xbmc.getCondVisibility("Control.IsVisible(52)") else (51 if xbmc.getCondVisibility("Control.IsVisible(51)") else 50)
    try:
        num_all = int(xbmc.getInfoLabel(f"Container({cid}).NumAllItems") or "0")
    except ValueError:
        num_all = 0
    try:
        num_items = int(xbmc.getInfoLabel(f"Container({cid}).NumItems") or "0")
    except ValueError:
        num_items = 0
    if max(num_all, num_items) <= 0:
        return

    win = xbmcgui.Window(10000)
    is_year_now = xbmc.getCondVisibility(f"Container.SortMethod({YEAR_SORT})")
    is_name_now = xbmc.getCondVisibility(" | ".join(f"Container.SortMethod({s})" for s in NAME_SORTS))
    was_desc = xbmc.getCondVisibility("Container.SortDirection(descending)")

    def _restore_direction(target_desc: bool):
        """MS-13.5j §1: Ensure Kodi does not reset DESC -> ASC after Container.SetSortMethod!"""
        now_desc = xbmc.getCondVisibility("Container.SortDirection(descending)")
        if now_desc != target_desc:
            xbmc.executebuiltin("Container.SetSortDirection")
            for _ in range(25):
                xbmc.sleep(25)
                if xbmc.getCondVisibility("Container.SortDirection(descending)") == target_desc:
                    break
            xbmc.sleep(90)

    if force_mode == "year":
        by_year = True
        if not is_year_now:
            xbmc.executebuiltin(f"Container.SetSortMethod({YEAR_SORT})")
            for _ in range(25):
                xbmc.sleep(30)
                if xbmc.getCondVisibility(f"Container.SortMethod({YEAR_SORT})"):
                    break
            xbmc.sleep(80)
            _restore_direction(was_desc)
    elif force_mode == "alpha":
        by_year = False
        if not is_name_now:
            xbmc.executebuiltin("Container.SetSortMethod(29)")
            switched = False
            for _ in range(20):
                xbmc.sleep(30)
                if xbmc.getCondVisibility("Container.SortMethod(29) | Container.SortMethod(7) | Container.SortMethod(1)"):
                    switched = True
                    break
            if not switched:
                xbmc.executebuiltin("Container.SetSortMethod(7)")
                for _ in range(15):
                    xbmc.sleep(30)
                    if xbmc.getCondVisibility("Container.SortMethod(7) | Container.SortMethod(29) | Container.SortMethod(1)"):
                        break
            xbmc.sleep(80)
            _restore_direction(was_desc)
    else:
        # Opening directly: NEVER change sort on incompatible sort methods!
        if not is_year_now and not is_name_now:
            win.setProperty("ms_jump_mode", "CHOICE")
            for slot in range(1, SLOTS + 1):
                win.clearProperty(f"ms_jump_lbl_{slot}")
                win.clearProperty(f"ms_jump_pos_{slot}")
            for _ in range(20):
                if xbmc.getCondVisibility("Control.IsVisible(5607)"):
                    break
                xbmc.sleep(15)
            xbmc.executebuiltin("SetFocus(5607)")
            return
        by_year = is_year_now

    ignore_art = True
    try:
        res = rpc("Settings.GetSettingValue", {"setting": "filelists.ignorethewhensorting"})
        val = res.get("result", {}).get("value")
        if isinstance(val, bool):
            ignore_art = val
    except Exception:
        pass

    try:
        num_all = int(xbmc.getInfoLabel(f"Container({cid}).NumAllItems") or "0")
    except ValueError:
        num_all = 0
    try:
        num_items = int(xbmc.getInfoLabel(f"Container({cid}).NumItems") or "0")
    except ValueError:
        num_items = 0
    has_parent = xbmc.getCondVisibility(f"Container({cid}).ListItemAbsolute(0).IsParentFolder")
    start_idx = 1 if has_parent else 0
    total_slots = max(num_all, num_items + start_idx)
    end_idx = min(total_slots, 4000)

    is_decades = False
    if by_year:
        raw_vals = []
        for i in range(end_idx):
            if has_parent and i == 0:
                raw_vals.append(None)
                continue
            title = (xbmc.getInfoLabel(f"Container({cid}).ListItemAbsolute({i}).Label") or "").strip()
            if not title or title == "..":
                raw_vals.append(None)
                continue
            raw_vals.append(xbmc.getInfoLabel(f"Container({cid}).ListItemAbsolute({i}).Year") or "")
        entries, is_decades = _next_years(raw_vals, max_years=27)
        cur_yr = (xbmc.getInfoLabel(f"Container({cid}).ListItem.Year") or "").strip()[:4]
        cur_names = (cur_yr, (cur_yr[:3] + "0") if (len(cur_yr) == 4 and cur_yr.isdigit()) else "#")
    else:
        raw_chars = []
        for i in range(end_idx):
            if has_parent and i == 0:
                raw_chars.append(None)
                continue
            title = (xbmc.getInfoLabel(f"Container({cid}).ListItemAbsolute({i}).Label") or "").strip()
            if not title or title == "..":
                raw_chars.append(None)
                continue
            sl = (xbmc.getInfoLabel(f"Container({cid}).ListItemAbsolute({i}).SortLetter") or "").strip()
            if sl:
                raw_chars.append(sl[:1])
            else:
                cleaned = _strip_sort_article(title) if ignore_art else title
                raw_chars.append((cleaned[:1] or title[:1]) if (cleaned or title) else "")
        entries = _next_letters(raw_chars)
        cur_sl = (xbmc.getInfoLabel(f"Container({cid}).ListItem.SortLetter") or "").strip()[:1]
        if not cur_sl:
            cur_t = (xbmc.getInfoLabel(f"Container({cid}).ListItem.Label") or "").strip()
            cur_sl = (_strip_sort_article(cur_t) if ignore_art else cur_t)[:1]
        cur_names = (cur_sl.upper(), _next_letter(cur_sl))

    # Next jump.py thinned(): step evenly if > SLOTS distinct keys (e.g. CJK/multi-script)
    if len(entries) > SLOTS:
        step = -(-len(entries) // SLOTS)
        entries = entries[::step][:SLOTS]

    win.setProperty("ms_jump_mode", ("DECENNI" if is_decades else "ANNO") if by_year else "A–Z")
    for slot in range(1, SLOTS + 1):
        if slot <= len(entries):
            lbl, pos = entries[slot - 1]
            win.setProperty(f"ms_jump_lbl_{slot}", lbl)
            win.setProperty(f"ms_jump_pos_{slot}", str(pos))
        else:
            win.clearProperty(f"ms_jump_lbl_{slot}")
            win.clearProperty(f"ms_jump_pos_{slot}")

    if keep_toggle_focus or not entries:
        for _ in range(20):
            if xbmc.getCondVisibility("Control.IsVisible(5609)"):
                break
            xbmc.sleep(15)
        xbmc.executebuiltin("SetFocus(5609)")
        return

    try:
        cur_item = int(xbmc.getInfoLabel(f"Container({cid}).CurrentItem") or "1")
    except ValueError:
        cur_item = 1
    cur_abs = cur_item if has_parent else max(0, cur_item - 1)
    focus_slot = _next_entry_of(entries, cur_abs, cur_names)
    target_btn = 5611 + focus_slot
    for _ in range(20):
        if xbmc.getCondVisibility(f"Control.IsVisible({target_btn})"):
            break
        xbmc.sleep(15)
    xbmc.executebuiltin(f"SetFocus({target_btn})")


def action_jump_open(_args):
    _populate_jump_bar(force_mode="", keep_toggle_focus=False)


def action_jump_set_mode(args):
    """MS-13.5i: Explicit user choice from CHOICE selector (A-Z or Anno) -> applies sort & focuses index."""
    mode = (args.get("mode") or "alpha").strip().lower()
    _populate_jump_bar(force_mode=("year" if mode == "year" else "alpha"), keep_toggle_focus=False)


def action_jump_toggle_mode(_args):
    """MS-13.5g/i/j: Toggle Jump Bar explicitly between A-Z (Title sort) and Anno/Decenni (Year sort) preserving Asc/Desc & keeping Jump Bar open."""
    cur_mode = (xbmcgui.Window(10000).getProperty("ms_jump_mode") or "").strip().upper()
    if cur_mode in ("ANNO", "DECENNI") or xbmc.getCondVisibility("Container.SortMethod(16)"):
        _populate_jump_bar(force_mode="alpha", keep_toggle_focus=True)
    else:
        _populate_jump_bar(force_mode="year", keep_toggle_focus=True)


def action_chapter_step(args):
    """MS-13.5d §9: Monotonic rapid Next/Prev Chapter stepper — prevents reloading same chapter while an async seek is still in flight!"""
    direction = (args.get("dir") or "next").lower()
    player = xbmc.Player()
    if not player.isPlayingVideo():
        return
    win = xbmcgui.Window(10000)
    try:
        cur_ch = int(xbmc.getInfoLabel("Player.Chapter") or "0")
        tot_ch = int(xbmc.getInfoLabel("Player.ChapterCount") or "0")
    except ValueError:
        cur_ch, tot_ch = 0, 0
    if tot_ch <= 1:
        xbmc.executebuiltin("PlayerControl(Next)" if direction == "next" else "PlayerControl(Previous)")
        return

    now = time.monotonic()
    prev_ts_s = win.getProperty("ms_chap_ts")
    prev_tgt_s = win.getProperty("ms_chap_tgt")
    base_ch = cur_ch if cur_ch >= 1 else 1
    try:
        if prev_ts_s and prev_tgt_s and (now - float(prev_ts_s)) < 2.5:
            pt = int(prev_tgt_s)
            if 1 <= pt <= tot_ch:
                base_ch = pt
    except ValueError:
        pass

    if direction == "next":
        if base_ch >= tot_ch:
            # Already at last chapter -> honor native Next (next playlist item if any, else stay cleanly)
            win.clearProperty("ms_chap_tgt")
            win.clearProperty("ms_chap_ts")
            xbmc.executebuiltin("PlayerControl(Next)")
            return
        target_ch = base_ch + 1
    else:
        if base_ch <= 1:
            win.setProperty("ms_chap_tgt", "1")
            win.setProperty("ms_chap_ts", str(now))
            try:
                player.seekTime(0.0)
            except Exception:
                xbmc.executebuiltin("PlayerControl(Previous)")
            return
        target_ch = base_ch - 1

    win.setProperty("ms_chap_tgt", str(target_ch))
    win.setProperty("ms_chap_ts", str(now))

    # Jump directly to target chapter timestamp via deduplicated Player.Chapters ranges ('0,16.6,16.6,33.3,...')
    raw_chaps = (xbmc.getInfoLabel("Player.Chapters") or "").strip()
    pcts = []
    if raw_chaps:
        for tok in raw_chaps.split(","):
            tok = tok.strip()
            try:
                v = float(tok)
            except ValueError:
                continue
            if not pcts or (v - pcts[-1]) > 0.01:
                pcts.append(v)
    try:
        total_sec = float(player.getTotalTime() or 0.0)
    except Exception:
        total_sec = 0.0

    if total_sec > 1.0 and len(pcts) >= target_ch:
        pct = max(0.0, min(99.5, pcts[target_ch - 1]))
        target_sec = (pct / 100.0) * total_sec
        if target_ch > 1:
            target_sec = min(total_sec - 0.5, target_sec + 0.30)
        player.seekTime(target_sec)
        return

    # Fallback: step directly via native Kodi chapter action
    xbmc.executebuiltin("Action(ChapterOrBigStepForward)" if direction == "next" else "Action(ChapterOrBigStepBack)")


def action_cycle_motion_speed(_args):
    """MS-13.5e §9: Cycle Animation Speed (Fast / Normal / Slow)."""
    cur = (xbmc.getInfoLabel("Skin.String(ms_motion_speed)") or "").strip().lower()
    order = ["normal", "fast", "slow"]
    idx = order.index(cur) if cur in order else 0
    nxt = order[(idx + 1) % len(order)]
    xbmc.executebuiltin(f"Skin.SetString(ms_motion_speed,{nxt})")
    labels = {"fast": loc(31225, "Fast"), "normal": loc(31226, "Normal"), "slow": loc(31227, "Slow")}
    notify(loc(31224, "Animation Speed"), labels.get(nxt, loc(31226, "Normal")))


def action_kb_open_suggestion(args):
    """Open a live local library autocomplete suggestion from DialogKeyboard."""
    idx = args.get("idx", "1")
    win = xbmcgui.Window(10000)
    title = win.getProperty(f"ms_kb_sug_{idx}")
    mtype = win.getProperty(f"ms_kb_type_{idx}")
    dbid = win.getProperty(f"ms_kb_id_{idx}")
    fpath = win.getProperty(f"ms_kb_file_{idx}")
    if not title:
        return
    # Save into recent searches (max 8 unique)
    rec_raw = xbmc.getInfoLabel("Skin.String(ms_recent_searches)") or ""
    recs = [r for r in rec_raw.split("|") if r and r.lower() != title.lower()]
    recs.insert(0, title)
    xbmc.executebuiltin(f"Skin.SetString(ms_recent_searches,{'|'.join(recs[:8])})")
    xbmc.executebuiltin("Dialog.Close(virtualkeyboard,true)")
    xbmc.sleep(150)
    if mtype == "tvshow" and dbid:
        xbmc.executebuiltin(f"ActivateWindow(Videos,videodb://tvshows/titles/{dbid}/,return)")
    elif mtype == "movie" and dbid:
        # Open native DialogVideoInfo directly for the matched movie via JSON-RPC details!
        res = rpc("VideoLibrary.GetMovieDetails", {
            "movieid": int(dbid),
            "properties": ["title", "year", "plot", "rating", "genre", "runtime", "file", "art", "playcount", "resume"],
        }).get("result", {}).get("moviedetails")
        if res:
            li = xbmcgui.ListItem(label=res.get("title", title), path=res.get("file", fpath), offscreen=True)
            tag = li.getVideoInfoTag()
            tag.setDbId(int(dbid))
            tag.setMediaType("movie")
            tag.setTitle(res.get("title", title))
            if res.get("year"):
                tag.setYear(int(res["year"]))
            if res.get("plot"):
                tag.setPlot(res["plot"])
            if res.get("rating"):
                tag.setRating(float(res["rating"]))
            if res.get("genre"):
                tag.setGenres(res["genre"])
            if res.get("runtime"):
                tag.setDuration(int(res["runtime"]))
            if res.get("playcount") is not None:
                tag.setPlaycount(int(res["playcount"]))
            if res.get("art"):
                li.setArt(res["art"])
            xbmcgui.Dialog().info(li)
        elif fpath:
            xbmc.executebuiltin(f'PlayMedia("{fpath}")')
    elif mtype == "recent":
        xbmc.executebuiltin("ActivateWindow(Videos,videodb://movies/titles/,return)")


def action_hero_info(_args):
    """MS-13.5M.2: Open native Kodi Info dialog for the exact item displayed in Home Hero,
    supporting movies, TV shows, episodes and compatible external plugin:// widgets,
    and cleanly restoring focus to button 9012 on close.
    """
    home_win = xbmcgui.Window(10000)
    fallback_order = (
        501, 511, 521, 502, 512, 522, 503, 513, 523, 504, 514, 524,
        505, 515, 525, 506, 516, 526, 507, 517, 527, 508, 518, 528,
    )
    candidates = []
    last_cid = (home_win.getProperty("ms_home_last_cid") or "").strip()
    if last_cid.isdigit():
        cid_int = int(last_cid)
        if cid_int in fallback_order:
            candidates.append(cid_int)
    for cid in fallback_order:
        if cid not in candidates:
            candidates.append(cid)

    target_cid = None
    for cid in candidates:
        num_str = (xbmc.getInfoLabel(f"Container({cid}).NumItems") or "").strip()
        try:
            num_items = int(num_str)
        except ValueError:
            num_items = 0
        if num_items <= 0:
            continue
        # Ensure the row's layout group (58xx) is active so we don't pick a hidden alternate layout container
        group_id = 5800 + (cid - 500)
        if not xbmc.getCondVisibility(f"Control.IsVisible({group_id})"):
            continue
        lbl = (xbmc.getInfoLabel(f"Container({cid}).ListItem.Label") or "").strip()
        if lbl:
            target_cid = cid
            break

    if not target_cid:
        return

    # Focus the exact container backing the Hero item and wait until Kodi confirms focus
    xbmc.executebuiltin(f"SetFocus({target_cid})")
    for _ in range(15):
        if xbmc.getCondVisibility(f"Control.HasFocus({target_cid})"):
            break
        xbmc.sleep(25)

    # Trigger native Kodi CDirectoryProvider::OnInfo -> CGUIContentUtils::ShowInfoForItem
    xbmc.executebuiltin("Action(Info)")

    # Wait up to 800ms for an info dialog to open
    info_cond = "Window.IsActive(movieinformation) | Window.IsActive(addoninformation) | Window.IsActive(songinformation) | Window.IsActive(musicinformation)"
    opened = False
    for _ in range(16):
        if xbmc.getCondVisibility(info_cond):
            opened = True
            break
        xbmc.sleep(50)

    if opened:
        monitor = xbmc.Monitor()
        while not monitor.abortRequested() and xbmc.getCondVisibility(info_cond):
            xbmc.sleep(150)

    # Restore focus to Home Hero Info button (9012) if we are still on Home and not playing video
    if xbmc.getCondVisibility("Window.IsActive(home) + !Player.HasVideo"):
        xbmc.executebuiltin("SetFocus(9012)")


def action_show_plot(_args):
    """Display complete plot text in Kodi native text viewer (respecting Spoiler Guard!)."""
    title = xbmc.getInfoLabel("ListItem.Title") or xbmc.getInfoLabel("ListItem.Label") or "MEDIA Studio"
    spoiler = xbmc.getCondVisibility("Skin.HasSetting(ms_spoiler_guard)")
    is_ep = xbmc.getCondVisibility("String.IsEqual(ListItem.DBType,episode)")
    unwatched = xbmc.getCondVisibility("Integer.IsEqual(ListItem.PlayCount,0) + !ListItem.IsResumable")
    if spoiler and is_ep and unwatched:
        plot = xbmc.getLocalizedString(31072) or "Trama nascosta (protezione spoiler attiva)"
    else:
        plot = xbmc.getInfoLabel("ListItem.Plot") or xbmc.getInfoLabel("ListItem.PlotOutline") or ""
    if plot:
        xbmcgui.Dialog().textviewer(title, plot)


def main():
    try:
        args = parse_args()
        act = args.get("action", "")
        if act == "toggle_watched":
            action_toggle_watched(args)
        elif act == "open_rating":
            action_open_rating(args)
        elif act == "save_rating":
            action_save_rating(args)
        elif act == "toggle_fav":
            action_toggle_fav(args)
        elif act == "set_direct_play":
            action_set_direct_play(args)
        elif act == "set_profile":
            action_set_profile(args)
        elif act == "set_theme":
            action_set_theme(args)
        elif act == "theme_preview_init":
            action_theme_preview_init(args)
        elif act == "preview_theme":
            action_preview_theme(args)
        elif act == "preview_glow":
            action_preview_glow(args)
        elif act == "apply_preview_theme":
            action_apply_preview_theme(args)
        elif act == "cancel_preview_theme":
            action_cancel_preview_theme(args)
        elif act == "set_glow_intensity":
            action_set_glow_intensity(args)
        elif act == "extract_ambient":
            action_extract_ambient(args)
        elif act == "home_init":
            _ensure_home_slots()
        elif act == "home_move":
            action_home_move(args)
        elif act == "home_cycle_source":
            action_home_cycle_source(args)
        elif act == "widget_picker":
            action_widget_picker(args, start_in_config=False)
        elif act == "widget_config":
            action_widget_picker(args, start_in_config=True)
        elif act == "home_cycle_layout":
            action_home_cycle_layout(args)
        elif act == "home_rename":
            action_home_rename(args)
        elif act == "home_reset":
            action_home_reset(args)
        elif act == "sidebar_init":
            action_sidebar_init(args)
        elif act == "sidebar_toggle":
            action_sidebar_toggle(args)
        elif act == "sidebar_move":
            action_sidebar_move(args)
        elif act == "sidebar_reset":
            action_sidebar_reset(args)
        elif act == "set_ep_view":
            action_set_ep_view(args)
        elif act == "cycle_clearlogo":
            action_cycle_clearlogo(args)
        elif act == "cycle_sidebar_style":
            action_cycle_sidebar_style(args)
        elif act == "cycle_canvas_mode":
            action_cycle_canvas_mode(args)
        elif act == "cycle_motion_level":
            action_cycle_motion_level(args)
        elif act == "cycle_motion_speed":
            action_cycle_motion_speed(args)
        elif act == "jump_open":
            action_jump_open(args)
        elif act == "jump_set_mode":
            action_jump_set_mode(args)
        elif act == "jump_toggle_mode":
            action_jump_toggle_mode(args)
        elif act == "chapter_step":
            action_chapter_step(args)
        elif act == "kb_open_suggestion":
            action_kb_open_suggestion(args)
        elif act == "show_plot":
            action_show_plot(args)
        elif act == "hero_info":
            action_hero_info(args)
        elif act == "color_picker":
            action_color_picker(args)
    except Exception as exc:
        xbmc.log(f"[MEDIA Studio] ms_actions error: {exc}", xbmc.LOGERROR)


if __name__ == "__main__":
    main()
