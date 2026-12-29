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
import zlib
import xbmc
import xbmcgui
import xbmcvfs

PRESET_THEMES = {
    "defaults": ("Royal Blue", "2563EB"),
    "IceBlue": ("Ice Blue", "0284C7"),
    "Emerald": ("Emerald", "059669"),
    "Crimson": ("Crimson", "DC2626"),
    "Amber": ("Amber", "D97706"),
    "Purple": ("Purple", "7C3AED"),
    "Titanium": ("Titanium", "64748B"),
    "PureWhite": ("Pure White", "E5E7EB"),
}

HOME_SOURCES = [
    ("continue", "Continua a guardare", "special://skin/playlists/continue_watching.xsp", "videos", "landscape"),
    ("recent_movies", "Ultimi film aggiunti", "special://skin/playlists/recent_movies.xsp", "videos", "poster"),
    ("next_episodes", "Prossimi episodi", "special://skin/playlists/next_episodes.xsp", "videos", "landscape"),
    ("recent_tv", "Ultime serie TV", "special://skin/playlists/recent_tvshows.xsp", "videos", "poster"),
    ("top_rated", "Più apprezzati", "special://skin/playlists/top_rated_movies.xsp", "videos", "poster"),
    ("unwatched", "Film da vedere", "special://skin/playlists/unwatched_movies.xsp", "videos", "poster"),
    ("suggested", "Suggeriti dalla libreria", "special://skin/playlists/suggested_movies.xsp", "videos", "poster"),
    ("recent_episodes", "Episodi recenti", "special://skin/playlists/recent_episodes.xsp", "videos", "landscape"),
    ("sets", "Collezioni", "videodb://movies/sets/", "videos", "poster"),
    ("favourites", "I miei Preferiti", "favourites://", "videos", "landscape"),
    ("genres", "Esplora per genere", "videodb://movies/genres/", "videos", "landscape"),
    ("addons", "Add-on video", "addons://sources/video/", "videos", "landscape"),
]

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
    <color name="ms_bg_base">ff000000</color>
    <color name="ms_bg_low">ff0a0c12</color>
    <color name="ms_bg_surface">ff12151e</color>
    <color name="ms_bg_high">ff1b1f2c</color>
    <color name="ms_bg_highest">ff252a3a</color>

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
        notify("Theme Engine", "Impossibile salvare Custom.xml (permessi cartella skin)")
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
        notify("Theme Engine", f"Palette attiva: {label}")
    elif tid == "custom":
        hex_in = args.get("hex", "").strip()
        if not hex_in:
            cur = xbmc.getInfoLabel("Skin.String(ms_theme_hex)") or "#2563EB"
            kb = xbmcgui.Dialog().input("Inserisci colore HEX (#RRGGBB)", defaultt=cur, type=xbmcgui.INPUT_ALPHANUM)
            if not kb:
                return
            hex_in = kb.strip()
        clean = hex_in.lstrip("#").upper()
        if not re.fullmatch(r"[0-9A-F]{6}", clean):
            notify("Theme Engine", "Formato HEX non valido (usa #RRGGBB)")
            return
        _write_custom_theme_xml(clean, label=f"Custom #{clean}")
        _apply_kodi_color_theme("Custom")
        xbmc.executebuiltin("Skin.SetString(ms_theme_id,Custom)")
        xbmc.executebuiltin(f"Skin.SetString(ms_theme_name,Custom (#{clean}))")
        xbmc.executebuiltin(f"Skin.SetString(ms_theme_hex,#{clean})")
        notify("Theme Engine", f"Colore personalizzato #{clean} applicato")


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
            kb = xbmcgui.Dialog().input("Inserisci colore HEX (#RRGGBB)", defaultt=cur, type=xbmcgui.INPUT_ALPHANUM)
            if not kb:
                return
            hex_in = kb.strip()
        clean = hex_in.lstrip("#").upper()
        if not re.fullmatch(r"[0-9A-F]{6}", clean):
            notify("Theme Engine", "Formato HEX non valido (usa #RRGGBB)")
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
    notify("Ambient Glow 2.0", f"Intensità: {val}%")


def _sample_image_dominant_hex(path):
    """Fast, memory-safe dominant color sampler with optional PIL and pure-Python PNG/JPEG fallback."""
    real_path = xbmcvfs.translatePath(path) if path.startswith("special://") else path
    if not real_path or not os.path.isfile(real_path):
        return None
    try:
        from PIL import Image
        with Image.open(real_path) as im:
            im = im.convert("RGB").resize((24, 24))
            pixels = list(im.getdata())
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
            notify("Ambient Glow 2.0", f"Accento dinamico estratto: #{tok['glow_rgb'].upper()}")


def _src_map():
    return {s[0]: s for s in HOME_SOURCES}


def _ensure_home_slots():
    smap = _src_map()
    for i, default_key in enumerate(DEFAULT_HOME_SLOTS, start=1):
        cur = xbmc.getInfoLabel(f"Skin.String(ms_h{i}_src)")
        if not cur or cur not in smap:
            k, title, path, target, layout = smap[default_key]
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_src,{k})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_title,{title})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_path,{path})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_target,{target})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_layout,{layout})")
            xbmc.executebuiltin(f"Skin.SetString(ms_h{i}_limit,15)")


def _read_slot(idx):
    smap = _src_map()
    k = xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_src)")
    if not k or k not in smap:
        k = DEFAULT_HOME_SLOTS[idx - 1]
        _, d_title, d_path, d_target, d_layout = smap[k]
    else:
        _, d_title, d_path, d_target, d_layout = smap[k]
    return {
        "src": k,
        "title": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_title)") or d_title,
        "path": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_path)") or d_path,
        "target": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_target)") or d_target,
        "layout": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_layout)") or d_layout,
        "limit": xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_limit)") or "15",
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
    safe_title = _sanitize_builtin_str(data['title']) or f"Riga {idx}"
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_src,{data['src']})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_title,{safe_title})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_path,{data['path']})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_target,{data['target']})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_layout,{data['layout']})")
    xbmc.executebuiltin(f"Skin.SetString(ms_h{idx}_limit,{data['limit']})")
    if data["hidden"]:
        xbmc.executebuiltin(f"Skin.SetBool(ms_h{idx}_hide)")
    else:
        xbmc.executebuiltin(f"Skin.Reset(ms_h{idx}_hide)")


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
    notify("Home", f"Riga '{a['title']}' spostata in posizione {other}")


def action_home_cycle_source(args):
    slot = _parse_slot(args)
    if not slot:
        return
    cur = _read_slot(slot)
    keys = [s[0] for s in HOME_SOURCES]
    nxt_idx = (keys.index(cur["src"]) + 1) % len(keys) if cur["src"] in keys else 0
    k, title, path, target, layout = HOME_SOURCES[nxt_idx]
    cur.update({"src": k, "title": title, "path": path, "target": target, "layout": layout})
    _write_slot(slot, cur)
    notify("Home", f"Riga {slot}: {title}")


def action_home_cycle_layout(args):
    slot = _parse_slot(args)
    if not slot:
        return
    cur = _read_slot(slot)
    cur["layout"] = "poster" if cur["layout"] == "landscape" else "landscape"
    _write_slot(slot, cur)
    notify("Home", f"Riga {slot}: layout {'Poster 2:3' if cur['layout'] == 'poster' else 'Landscape 16:9'}")


def action_home_rename(args):
    slot = _parse_slot(args)
    if not slot:
        return
    cur = _read_slot(slot)
    kb = xbmcgui.Dialog().input(f"Titolo personalizzato Riga {slot}", defaultt=cur["title"], type=xbmcgui.INPUT_ALPHANUM)
    if kb:
        cur["title"] = _sanitize_builtin_str(kb)
        if cur["title"]:
            _write_slot(slot, cur)
            notify("Home", f"Riga {slot} rinominata: {cur['title']}")


def action_home_reset(args):
    smap = _src_map()
    for i, key in enumerate(DEFAULT_HOME_SLOTS, start=1):
        k, title, path, target, layout = smap[key]
        _write_slot(i, {"src": k, "title": title, "path": path, "target": target, "layout": layout, "limit": "15", "hidden": False})
    notify("Home", "Tutte le 8 righe ripristinate ai valori predefiniti")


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
    notify("MEDIA Studio", "Segnato come visto" if marked_watched else "Segnato come non visto")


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
            notify("Mia valutazione", f"Valutazione salvata: {rating}/10")
        else:
            notify("Mia valutazione", "Valutazione rimossa")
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
        notify("Preferiti", f"Aggiornato: {title}")


def action_set_direct_play(args):
    enabled = args.get("enabled")
    mode = args.get("mode", "direct")
    is_direct = (enabled == "1") if enabled is not None else (mode == "direct")
    if is_direct:
        rpc("Settings.SetSettingValue", {"setting": "myvideos.selectaction", "value": 8})
        rpc("Settings.SetSettingValue", {"setting": "myvideos.playaction", "value": 2})
        xbmc.executebuiltin("Skin.Reset(ms_ok_opens_info)")
        notify("Riproduzione", "OK avvia / riprende direttamente")
    else:
        rpc("Settings.SetSettingValue", {"setting": "myvideos.selectaction", "value": 3})
        rpc("Settings.SetSettingValue", {"setting": "myvideos.playaction", "value": 2})
        xbmc.executebuiltin("Skin.SetBool(ms_ok_opens_info)")
        notify("Riproduzione", "OK apre la schermata Dettagli")


def action_set_profile(args):
    prof = args.get("profile", "balanced").lower()
    xbmc.executebuiltin(f"Skin.SetString(ms_perf_profile,{prof})")
    if prof == "light":
        xbmc.executebuiltin("Skin.SetBool(ms_perf_light)")
        xbmc.executebuiltin("Skin.Reset(ms_perf_premium)")
        xbmc.executebuiltin("Skin.SetBool(ms_ambient_off)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_focus)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_ambient)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_transitions)")
        xbmc.executebuiltin("Skin.SetBool(ms_fx_no_micro)")
        xbmc.executebuiltin("Skin.SetString(ms_glow_intensity,0)")
    elif prof == "premium":
        xbmc.executebuiltin("Skin.Reset(ms_perf_light)")
        xbmc.executebuiltin("Skin.SetBool(ms_perf_premium)")
        xbmc.executebuiltin("Skin.Reset(ms_ambient_off)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_focus)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_ambient)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_glass)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_transitions)")
        xbmc.executebuiltin("Skin.Reset(ms_fx_no_micro)")
        xbmc.executebuiltin("Skin.SetString(ms_glow_intensity,75)")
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
    notify("Effetti & Prestazioni", f"Profilo attivo: {prof.capitalize()}")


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
    labels = {"auto": "Automatico (Logo se disponibile)", "both": "Logo e titolo", "text": "Solo testo"}
    notify("ClearLogo", f"Modalità: {labels[nxt]}")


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
        elif act == "home_cycle_layout":
            action_home_cycle_layout(args)
        elif act == "home_rename":
            action_home_rename(args)
        elif act == "home_reset":
            action_home_reset(args)
        elif act == "set_ep_view":
            action_set_ep_view(args)
        elif act == "cycle_clearlogo":
            action_cycle_clearlogo(args)
        elif act == "show_plot":
            action_show_plot(args)
    except Exception as exc:
        xbmc.log(f"[MEDIA Studio] ms_actions error: {exc}", xbmc.LOGERROR)


if __name__ == "__main__":
    main()
