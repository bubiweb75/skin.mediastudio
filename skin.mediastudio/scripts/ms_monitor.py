# -*- coding: utf-8 -*-
"""MEDIA Studio — Ultra-lightweight Adaptive Monitor (v1.1.0+beta.2).

Features (zero overhead during 4K HDR / Dolby Vision video playback):
1. First-run Sidebar migration: Cinematica default on new installs, preserves OLED Glass for existing users.
2. Adaptive Library Position indicator (ms_lib_pos_text / ms_lib_pos_pct).
3. Dual-Slot A/B Dynamic Bias Light:
   - Reads Kodi's already-cached local thumbnails via xbmc.getCacheThumbName() + xbmcvfs.File (works 100% locally on Android TV even for SMB/NAS/HTTP artwork, zero network downloads!).
   - Fast Pillow extractor when PIL is installed + pure-Python stdlib Baseline JPEG DC-block & PNG IDAT fallback when PIL is absent (Android TV 32-bit Bravia!).
   - 36-bin circular HSV weighted (S*V) primary + secondary (>=40 deg) pair, scaled by ms_glow_intensity, 0.20s debounce, LRU+JSON cache.
4. Logo Verdict for dark ClearLogos on OLED (ms_logo_halo).
5. Clean Italian Weather Condition Normalizer (ms_weather_cond & ms_weather_day1..6) for mixed EN/IT weather providers (e.g. weather.gismeteo).
6. Live Local Keyboard Autocomplete & Recent Searches (only active while virtualkeyboard is open).
7. Auto OLED Day/Night Canvas (checks Weather Sunrise/Sunset every 5 min when ms_canvas_mode == auto).
"""
import colorsys
import datetime
import io
import json
import math
import os
import re
import struct
import threading
import time
import urllib.parse
import zlib
from collections import OrderedDict
import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

_ADDON = xbmcaddon.Addon("skin.mediastudio")


def _loc(sid, fallback=""):
    val = _ADDON.getLocalizedString(sid) or xbmc.getLocalizedString(sid)
    return val if val else fallback

try:
    from PIL import Image
    Image.preinit()
    HAS_PIL = True
except Exception:
    HAS_PIL = False

PROP_ALIVE = "ms_monitor_alive"
PROP_TEXT = "ms_lib_pos_text"
PROP_PCT = "ms_lib_pos_pct"
SKIN_ID = "skin.mediastudio"
THUMBS_ROOT = "special://thumbnails/"
BIAS_CACHE_DIR = "special://profile/addon_data/skin.mediastudio/"
BIAS_CACHE_FILE = BIAS_CACHE_DIR + "bias_cache_v3.json"
LOGO_CACHE_FILE = BIAS_CACHE_DIR + "logo_verdict_cache.json"
CACHE_MAX = 500

# Ordered longest-first weather translation & Italian phrasing cleanup table
_WEATHER_IT_MAP = (
    ("mainly cloudy", "prevalentemente nuvoloso"),
    ("mostly cloudy", "molto nuvoloso"),
    ("partly cloudy", "parzialmente nuvoloso"),
    ("scattered clouds", "nubi sparse"),
    ("broken clouds", "nuvolosità irregolare"),
    ("few clouds", "poche nuvole"),
    ("mainly clear", "prevalentemente sereno"),
    ("mostly clear", "prevalentemente sereno"),
    ("mainly sunny", "prevalentemente soleggiato"),
    ("mostly sunny", "prevalentemente soleggiato"),
    ("partly sunny", "parzialmente soleggiato"),
    ("clear sky", "cielo sereno"),
    ("light rain showers", "brevi rovesci leggeri"),
    ("heavy rain showers", "rovesci intensi"),
    ("rain showers", "rovesci"),
    ("light drizzle", "pioviggine leggera"),
    ("heavy drizzle", "pioviggine intensa"),
    ("freezing rain", "pioggia gelata"),
    ("light rain", "pioggia leggera"),
    ("moderate rain", "pioggia moderata"),
    ("heavy rain", "pioggia intensa"),
    ("light snow", "neve leggera"),
    ("moderate snow", "neve moderata"),
    ("heavy snow", "neve intensa"),
    ("snow showers", "rovesci di neve"),
    ("thunderstorms", "temporali"),
    ("thunderstorm", "temporale"),
    ("freezing fog", "nebbia gelata"),
    ("overcast", "coperto"),
    ("cloudy", "nuvoloso"),
    ("drizzle", "pioviggine"),
    ("showers", "rovesci"),
    ("sunny", "soleggiato"),
    ("clear", "sereno"),
    ("fair", "sereno"),
    ("rain", "pioggia"),
    ("snow", "neve"),
    ("sleet", "nevischio"),
    ("hail", "grandine"),
    ("foggy", "nebbia"),
    ("fog", "nebbia"),
    ("mist", "foschia"),
    ("haze", "foschia"),
    ("windy", "ventoso"),
    ("breezy", "brezza"),
    # Fix awkward inverted Italian phrases emitted by some weather add-ons (e.g. "Leggera Pioggia")
    ("leggera pioggia", "pioggia leggera"),
    ("moderata pioggia", "pioggia moderata"),
    ("forte pioggia", "pioggia intensa"),
    ("intensa pioggia", "pioggia intensa"),
    ("leggera neve", "neve leggera"),
    ("forte neve", "neve intensa"),
    ("leggera pioviggine", "pioviggine leggera"),
)


def _normalize_weather_it(raw: str) -> str:
    """Normalize mixed EN/IT weather strings into natural sentence-cased Italian."""
    s = (raw or "").strip()
    if not s:
        return ""
    parts = [p.strip() for p in re.split(r"[,;/]+", s) if p.strip()]
    out = []
    for part in parts:
        low = re.sub(r"\s+", " ", part.lower()).strip()
        replaced = low
        for src, dst in _WEATHER_IT_MAP:
            if replaced == src:
                replaced = dst
                break
            if re.search(r"\b" + re.escape(src) + r"\b", replaced):
                replaced = re.sub(r"\b" + re.escape(src) + r"\b", dst, replaced)
        replaced = re.sub(r"\s+", " ", replaced).strip()
        if replaced and (not out or out[-1] != replaced):
            out.append(replaced)
    joined = ", ".join(out)
    if not joined:
        return ""
    return joined[0].upper() + joined[1:]


def _update_weather_normalized(win) -> None:
    """Publish clean Italian weather condition & 6-day outlook properties when Kodi UI is Italian."""
    lang = (xbmc.getInfoLabel("System.Language") or "").strip().lower()
    if not (lang.startswith("italian") or lang == "it"):
        win.clearProperty("ms_weather_cond")
        for i in range(1, 7):
            win.clearProperty(f"ms_weather_day{i}")
        return
    raw_cur = (
        xbmc.getInfoLabel("Weather.Data(Current.Condition)")
        or xbmc.getInfoLabel("Weather.Conditions")
        or xbmc.getInfoLabel("Window(Weather).Property(Current.Condition)")
        or ""
    ).strip()
    if raw_cur:
        win.setProperty("ms_weather_cond", _normalize_weather_it(raw_cur))
    else:
        win.clearProperty("ms_weather_cond")
    for i in range(1, 7):
        raw_d = (xbmc.getInfoLabel(f"Weather.Data(Daily.{i}.Outlook)") or "").strip()
        if raw_d:
            win.setProperty(f"ms_weather_day{i}", _normalize_weather_it(raw_d))
        else:
            win.clearProperty(f"ms_weather_day{i}")


def _migrate_legacy_home_titles() -> None:
    """Clear legacy persisted Italian default widget titles so HomeSlotTitle1..8 localize live in IT/EN."""
    legacy = {
        "Continua a guardare", "Ultimi film aggiunti", "Prossimi episodi", "Ultime serie TV",
        "Più apprezzati", "Film da vedere", "Suggeriti dalla libreria", "Episodi recenti",
        "Collezioni", "I miei Preferiti", "Esplora per genere", "Add-on video",
    }
    for i in range(1, 9):
        src = (xbmc.getInfoLabel(f"Skin.String(ms_h{i}_src)") or "").strip()
        title = (xbmc.getInfoLabel(f"Skin.String(ms_h{i}_title)") or "").strip()
        if src != "custom" and title in legacy:
            xbmc.executebuiltin(f"Skin.Reset(ms_h{i}_title)")


def _clear_bias(win) -> None:
    """Immediately clear all Bias Light properties so zero stale colors bleed across screens."""
    win.clearProperty("ms_bias_a1")
    win.clearProperty("ms_bias_a2")
    win.clearProperty("ms_bias_b1")
    win.clearProperty("ms_bias_b2")
    win.clearProperty("ms_bias_valid")


def _clear_pos(win) -> None:
    win.clearProperty(PROP_TEXT)
    win.clearProperty(PROP_PCT)


def _init_sidebar_style_default() -> None:
    """Set Cinematic sidebar as default for new installs while preserving existing users' style."""
    if xbmc.getInfoLabel("Skin.String(ms_sidebar_style)").strip():
        return
    legacy_strings = (
        "ms_theme", "ms_perf_profile", "ms_glow_intensity", "ms_clearlogo_mode",
        "ms_view_movies", "ms_view_tvshows", "ms_view_episodes", "ms_h1_src", "ms_sb1_id",
    )
    legacy_bools = (
        "ms_soft_dark", "ms_spoiler_guard", "ms_direct_play", "ms_fx_no_glass",
        "ms_ambient_off", "ms_perf_light", "ms_perf_premium",
    )
    has_legacy = any(xbmc.getInfoLabel(f"Skin.String({k})").strip() for k in legacy_strings) or any(
        xbmc.getCondVisibility(f"Skin.HasSetting({k})") for k in legacy_bools
    )
    if has_legacy:
        preserved = "black" if xbmc.getCondVisibility("Skin.HasSetting(ms_fx_no_glass)") else "glass"
        xbmc.executebuiltin(f"Skin.SetString(ms_sidebar_style,{preserved})")
    else:
        xbmc.executebuiltin("Skin.SetString(ms_sidebar_style,cinematic)")


def _cached_thumb_path(url: str) -> str:
    """Locate Kodi's locally cached thumbnail copy (works for SMB/NFS/HTTP/image:// on Android TV!)."""
    if not url:
        return ""
    raw = url.strip()
    inner = raw[8:] if raw.startswith("image://") else raw
    unquoted = urllib.parse.unquote(inner).rstrip("/")
    for candidate in (unquoted, raw, inner.rstrip("/")):
        if not candidate:
            continue
        try:
            name = xbmc.getCacheThumbName(candidate)
            if not name:
                continue
            stem = name.rsplit(".", 1)[0]
            for ext in (".jpg", ".png"):
                p = f"{THUMBS_ROOT}{name[0]}/{stem}{ext}"
                if xbmcvfs.exists(p):
                    return p
        except Exception:
            continue
    return ""


def _read_artwork_bytes(raw_url: str) -> bytes:
    """Read artwork bytes strictly locally: prefer Kodi thumbnail cache, then local VFS/filesystem."""
    if not raw_url:
        return b""
    # 1. Prefer Kodi's already-cached thumbnail (fast, local, small, works on SMB/HTTP!)
    cached = _cached_thumb_path(raw_url)
    if cached:
        f = xbmcvfs.File(cached)
        try:
            data = bytes(f.readBytes())
            if data:
                return data
        except Exception:
            pass
        finally:
            f.close()
    # 2. Direct local path fallback (never downloads remote HTTP/SMB directly)
    p = raw_url.strip()
    if p.startswith("image://"):
        p = urllib.parse.unquote(p[8:]).rstrip("/")
    if p.startswith(("http://", "https://", "plugin://", "smb://", "nfs://", "upnp://")):
        return b""
    local = xbmcvfs.translatePath(p)
    if local and os.path.isfile(local):
        try:
            with open(local, "rb") as fp:
                return fp.read(2 * 1024 * 1024)
        except Exception:
            return b""
    return b""


# ---------------------------------------------------------------------------
# Pure-Python stdlib JPEG DC-block & PNG RGB sampler (Android TV without PIL!)
# ---------------------------------------------------------------------------
def _decode_jpeg_dc_rgb(data: bytes):
    """Extract 1/8-res MCU DC RGB pixels from a baseline JPEG using Python stdlib only."""
    n = len(data)
    if n < 20 or data[:2] != b"\xff\xd8":
        return []
    pos = 2
    quant = {}
    huff_dc = {}
    huff_ac = {}
    comps = []
    width = height = 0
    dri = 0
    sos_pos = -1
    sos_comps = []

    while pos + 4 <= n:
        if data[pos] != 0xFF:
            pos += 1
            continue
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        m = data[pos]
        pos += 1
        if m in (0xD8, 0xD9) or (0xD0 <= m <= 0xD7) or m == 0x01:
            if m == 0xD9:
                break
            continue
        if pos + 2 > n:
            break
        seglen = (data[pos] << 8) | data[pos + 1]
        seg_end = pos + seglen
        if seg_end > n or seglen < 2:
            break
        p = pos + 2
        if m == 0xDB:  # DQT
            while p < seg_end:
                pq_tq = data[p]
                p += 1
                pq, tq = pq_tq >> 4, pq_tq & 0x0F
                if pq == 0:
                    quant[tq] = data[p]
                    p += 64
                else:
                    quant[tq] = (data[p] << 8) | data[p + 1]
                    p += 128
        elif m == 0xC0:  # SOF0 baseline
            height = (data[p + 1] << 8) | data[p + 2]
            width = (data[p + 3] << 8) | data[p + 4]
            nf = data[p + 5]
            p += 6
            comps = []
            for _ in range(nf):
                cid = data[p]
                hv = data[p + 1]
                tq = data[p + 2]
                comps.append((cid, hv >> 4, hv & 0x0F, tq))
                p += 3
        elif m == 0xC2:  # Progressive JPEG not supported by DC-only pass
            return []
        elif m == 0xC4:  # DHT
            while p < seg_end:
                tc_th = data[p]
                p += 1
                tc, th = tc_th >> 4, tc_th & 0x0F
                counts = data[p:p + 16]
                p += 16
                table = {}
                code = 0
                for bits in range(1, 17):
                    for _ in range(counts[bits - 1]):
                        if p < seg_end:
                            table[(bits, code)] = data[p]
                            p += 1
                        code += 1
                    code <<= 1
                if tc == 0:
                    huff_dc[th] = table
                else:
                    huff_ac[th] = table
        elif m == 0xDD:  # DRI
            dri = (data[p] << 8) | data[p + 1]
        elif m == 0xDA:  # SOS
            ns = data[p]
            p += 1
            sos_comps = []
            for _ in range(ns):
                cid = data[p]
                td_ta = data[p + 1]
                sos_comps.append((cid, td_ta >> 4, td_ta & 0x0F))
                p += 2
            sos_pos = seg_end
            break
        pos = seg_end

    if sos_pos < 0 or len(comps) < 3 or width <= 0 or height <= 0:
        return []

    max_h = max(c[1] for c in comps)
    max_v = max(c[2] for c in comps)
    mcu_cols = (width + max_h * 8 - 1) // (max_h * 8)
    mcu_rows = (height + max_v * 8 - 1) // (max_v * 8)
    total_mcus = min(mcu_cols * mcu_rows, 4096)

    comp_map = {c[0]: c for c in comps}
    scan_info = []
    for cid, td, ta in sos_comps:
        if cid not in comp_map or td not in huff_dc or ta not in huff_ac:
            return []
        _, h, v, tq = comp_map[cid]
        scan_info.append((h * v, huff_dc[td], huff_ac[ta], quant.get(tq, 1)))

    # Unstuff entropy bytes (FF 00 -> FF; stop at marker)
    ebuf = bytearray()
    i = sos_pos
    while i < n:
        b = data[i]
        i += 1
        if b == 0xFF:
            if i >= n:
                break
            nb = data[i]
            if nb == 0x00:
                ebuf.append(0xFF)
                i += 1
            elif 0xD0 <= nb <= 0xD7:
                # Restart marker — stop cleanly if we already have enough MCUs
                break
            else:
                break
        else:
            ebuf.append(b)

    bit_pos = 0
    ebuf_len = len(ebuf) * 8

    def read_bits(k):
        nonlocal bit_pos
        if bit_pos + k > ebuf_len:
            return None
        val = 0
        for _ in range(k):
            byte_i = bit_pos >> 3
            bit_i = 7 - (bit_pos & 7)
            val = (val << 1) | ((ebuf[byte_i] >> bit_i) & 1)
            bit_pos += 1
        return val

    def decode_huff(tbl):
        nonlocal bit_pos
        code = 0
        for bits in range(1, 17):
            if bit_pos >= ebuf_len:
                return None
            byte_i = bit_pos >> 3
            bit_i = 7 - (bit_pos & 7)
            code = (code << 1) | ((ebuf[byte_i] >> bit_i) & 1)
            bit_pos += 1
            sym = tbl.get((bits, code))
            if sym is not None:
                return sym
        return None

    def recv_signed(cat):
        if cat == 0:
            return 0
        v = read_bits(cat)
        if v is None:
            return None
        if v < (1 << (cat - 1)):
            v -= (1 << cat) - 1
        return v

    preds = [0] * len(scan_info)
    samples = []
    step = max(1, total_mcus // 900)

    for mcu_idx in range(total_mcus):
        if dri and mcu_idx > 0 and (mcu_idx % dri) == 0:
            break
        dc_vals = []
        aborted = False
        for ci, (nblocks, dc_tbl, ac_tbl, q0) in enumerate(scan_info):
            acc = 0
            for _ in range(nblocks):
                cat = decode_huff(dc_tbl)
                if cat is None:
                    aborted = True
                    break
                diff = recv_signed(cat)
                if diff is None:
                    aborted = True
                    break
                preds[ci] += diff
                acc += preds[ci]
                # Skip AC coefficients
                k = 1
                while k < 64:
                    rs = decode_huff(ac_tbl)
                    if rs is None:
                        aborted = True
                        break
                    if rs == 0x00:
                        break
                    r = rs >> 4
                    s = rs & 0x0F
                    if s == 0:
                        k += 16 if r == 15 else 1
                    else:
                        if bit_pos + s > ebuf_len:
                            aborted = True
                            break
                        bit_pos += s
                        k += r + 1
                if aborted:
                    break
            if aborted:
                break
            dc_vals.append((acc / nblocks) * q0 / 8.0)
        if aborted:
            break
        if mcu_idx % step == 0 and len(dc_vals) >= 3:
            y = dc_vals[0] + 128.0
            cb = dc_vals[1]
            cr = dc_vals[2]
            r = max(0, min(255, int(round(y + 1.402 * cr))))
            g = max(0, min(255, int(round(y - 0.344136 * cb - 0.714136 * cr))))
            b = max(0, min(255, int(round(y + 1.772 * cb))))
            samples.append((r, g, b))
    return samples


def _decode_png_rgb(data: bytes):
    """Extract strided RGB samples from an 8-bit RGB/RGBA PNG using Python stdlib only."""
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return []
    pos = 8
    width = height = bit_depth = color_type = 0
    idat = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        cdata = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR" and len(cdata) >= 13:
            width, height, bit_depth, color_type = struct.unpack(">IIBB", cdata[:10])
        elif ctype == b"IDAT":
            idat.extend(cdata)
        elif ctype == b"IEND":
            break
    if bit_depth != 8 or color_type not in (2, 6) or width <= 0 or height <= 0:
        return []
    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    try:
        raw = zlib.decompress(bytes(idat))
    except Exception:
        return []
    if len(raw) < height * (stride + 1):
        return []
    prev = bytearray(stride)
    samples = []
    ystep = max(1, height // 36)
    xstep = max(1, width // 36)
    offset = 0
    for y in range(height):
        flt = raw[offset]
        offset += 1
        row = bytearray(raw[offset:offset + stride])
        offset += stride
        if flt == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif flt == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif flt == 3:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif flt == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF
        if y % ystep == 0:
            for x in range(0, width, xstep):
                ix = x * bpp
                if bpp == 4 and row[ix + 3] < 64:
                    continue
                samples.append((row[ix], row[ix + 1], row[ix + 2]))
        prev = row
    return samples


def _extract_hues_from_rgb(samples):
    """MS-13.5L §6: Area-dominant 36-bin circular HSV hue extraction.
    Prevents small bright warm highlights (lamps/explosions/logos) from hijacking predominantly cool/cyan/teal cinematic fanarts.
    """
    count = len(samples)
    if not count:
        return None
    bins = [[0.0, 0.0, 0.0] for _ in range(36)]
    total_w = 0.0
    for r, g, b in samples:
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if s < 0.10 or v < 0.08 or v > 0.98:
            continue
        # Area-dominant weighting: moderately saturated moody blues/cyans keep strong weight vs tiny neon highlights
        w = (0.35 + 0.65 * s) * (0.40 + 0.60 * v)
        ang = h * 2.0 * math.pi
        bkt = bins[int(h * 36.0) % 36]
        bkt[0] += w
        bkt[1] += w * math.cos(ang)
        bkt[2] += w * math.sin(ang)
        total_w += w
    if total_w / count < 0.015:
        return None

    def mean_hue(idxs):
        sx = sum(bins[i][1] for i in idxs)
        sy = sum(bins[i][2] for i in idxs)
        return math.degrees(math.atan2(sy, sx)) % 360.0

    top = max(range(36), key=lambda i: bins[i][0])
    h1 = mean_hue([(top + d) % 36 for d in (-1, 0, 1)])
    # Harmonious narrow analogous companion hue (15..42 deg) so cyan/blue fanarts NEVER drift toward yellow/green!
    h2 = (h1 + 18.0) % 360.0
    analogous = []
    for i in range(36):
        if bins[i][0] >= bins[top][0] * 0.25:
            hi = mean_hue([i])
            dist = min(abs(hi - h1) % 360.0, 360.0 - (abs(hi - h1) % 360.0))
            if 15.0 <= dist <= 42.0:
                analogous.append(i)
    if analogous:
        h2 = mean_hue([max(analogous, key=lambda i: bins[i][0])])
    return (round(h1, 1), round(h2, 1))


def _extract_bias_hues_from_bytes(data: bytes):
    """Extract (h1_deg, h2_deg) using Pillow if available, else stdlib JPEG/PNG fallback."""
    if not data:
        return None
    if HAS_PIL:
        try:
            im = Image.open(io.BytesIO(data))
            im.draft("RGB", (128, 128))
            im = im.convert("RGB")
            im.thumbnail((64, 64))
            raw = im.tobytes()
            it = iter(raw)
            samples = list(zip(it, it, it))
            return _extract_hues_from_rgb(samples)
        except Exception:
            pass
    # Pure-Python fallback (Android TV without Pillow, or exotic image fallback)
    try:
        if data[:2] == b"\xff\xd8":
            samples = _decode_jpeg_dc_rgb(data)
            if samples:
                return _extract_hues_from_rgb(samples)
        elif data[:8] == b"\x89PNG\r\n\x1a\n":
            samples = _decode_png_rgb(data)
            if samples:
                return _extract_hues_from_rgb(samples)
    except Exception:
        pass
    return None


def _hues_to_argb_pair(hues, intensity: str):
    """MS-13.5g §5: Continuous Natural Ambient Gradient (balanced OLED wash across 25/50/75/100%, muted saturation, zero poster bleed)."""
    if not hues:
        return ("", "")
    h1, h2 = hues
    cal = {
        "25": ("26", "24", 0.40, 0.42),
        "50": ("42", "3E", 0.42, 0.46),
        "75": ("5E", "58", 0.44, 0.50),
        "100": ("78", "72", 0.46, 0.54),
    }
    a1, a2, lval, sval = cal.get(intensity, ("42", "3E", 0.42, 0.46))

    def to_argb(hdeg, l_v, s_v, ahex):
        r, g, b = colorsys.hls_to_rgb((hdeg % 360.0) / 360.0, l_v, s_v)
        return f"{ahex}{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"

    return (to_argb(h1, lval, sval, a1), to_argb(h2, max(0.34, lval - 0.03), max(0.36, sval - 0.04), a2))


HOME_HERO_CIDS = (
    501, 511, 521, 502, 512, 522, 503, 513, 523,
    504, 514, 524, 505, 515, 525, 506, 516, 526,
    507, 517, 527, 508, 518, 528,
)


def _resolve_home_hero_cid(home_win=None) -> int:
    """Single source of truth for the active Home Hero container across all 24 containers (501..528)."""
    for cid in HOME_HERO_CIDS:
        if xbmc.getCondVisibility(f"Control.HasFocus({cid})"):
            return cid
    if home_win is None:
        home_win = xbmcgui.Window(10000)
    last_s = (home_win.getProperty("ms_home_last_cid") or "").strip()
    if last_s.isdigit():
        cid = int(last_s)
        if cid in HOME_HERO_CIDS:
            gid = 5800 + (cid - 500)
            if xbmc.getCondVisibility(f"Control.IsVisible({gid}) + Integer.IsGreater(Container({cid}).NumItems,0)"):
                return cid
    for cid in HOME_HERO_CIDS:
        gid = 5800 + (cid - 500)
        if xbmc.getCondVisibility(f"Control.IsVisible({gid}) + Integer.IsGreater(Container({cid}).NumItems,0)"):
            return cid
    return 0


def _norm_res(v: str) -> str:
    s = (v or "").strip().lower()
    if not s:
        return ""
    if s in ("4k", "2160"):
        return "4K UHD"
    if s == "1080":
        return "1080p"
    if s == "720":
        return "720p"
    if s in ("576", "480", "540"):
        return "SD"
    return f"{v.strip()}p"


def _norm_hdr(v: str) -> str:
    s = (v or "").strip().lower()
    if not s:
        return ""
    if s == "dolbyvision":
        return "Dolby Vision"
    if s == "hdr10plus":
        return "HDR10+"
    if s == "hdr10":
        return "HDR10"
    if s == "hlg":
        return "HLG"
    return v.strip()


def _norm_vcodec(v: str) -> str:
    s = (v or "").strip().lower()
    if not s:
        return ""
    if s in ("hevc", "h265"):
        return "HEVC"
    if s in ("h264", "avc1"):
        return "H.264"
    if s == "av1":
        return "AV1"
    if s == "vp9":
        return "VP9"
    if s == "mpeg4":
        return "MPEG-4"
    return v.strip()


def _norm_acodec(v: str) -> str:
    s = (v or "").strip().lower()
    if not s:
        return ""
    if "atmos" in s:
        return "Dolby Atmos"
    if any(k in s for k in ("dts_x", "dtsx", "dts:x", "dtshd_ma_x")):
        return "DTS:X"
    if "dtshd_ma" in s or s == "dtsma":
        return "DTS-HD MA"
    if "dtshd" in s:
        return "DTS-HD"
    if s == "truehd":
        return "TrueHD"
    if any(k in s for k in ("eac3", "ec-3")) or s == "ddplus":
        return "DD+"
    if s in ("ac3", "dolbydigital"):
        return "DD"
    if s == "dts":
        return "DTS"
    if "aac" in s:
        return "AAC"
    if s == "flac":
        return "FLAC"
    if s == "opus":
        return "Opus"
    if "pcm" in s:
        return "PCM"
    return v.strip()


def _norm_ach(v: str) -> str:
    s = (v or "").strip()
    if not s:
        return ""
    return {"8": "7.1", "6": "5.1", "2": "2.0", "1": "1.0"}.get(s, s)


def _sync_home_hero_properties(home_win):
    """Sync all ms_hero_* properties strictly from ONE active container (zero cross-item leakage)."""
    cid = _resolve_home_hero_cid(home_win)
    if not cid:
        return
    p = f"Container({cid}).ListItem"
    title = (xbmc.getInfoLabel(f"{p}.Title") or xbmc.getInfoLabel(f"{p}.Label") or "").strip()
    clearlogo = (xbmc.getInfoLabel(f"{p}.Art(clearlogo)") or "").strip()
    fanart = (
        xbmc.getInfoLabel(f"{p}.Art(fanart)")
        or xbmc.getInfoLabel(f"{p}.Art(tvshow.fanart)")
        or ""
    ).strip()
    plot = (xbmc.getInfoLabel(f"{p}.Plot") or "").strip()

    yr = (xbmc.getInfoLabel(f"{p}.Year") or "").strip()
    genre = (xbmc.getInfoLabel(f"{p}.Genre") or "").strip()
    dur_h = (xbmc.getInfoLabel(f"{p}.Duration(h)") or "").strip()
    dur_m = (xbmc.getInfoLabel(f"{p}.Duration(m)") or "").strip()
    dur_mins = (xbmc.getInfoLabel(f"{p}.Duration(mins)") or "").strip()
    dur_str = ""
    if dur_h.isdigit() and int(dur_h) > 0:
        dur_str = f"{dur_h}h {dur_m}min" if (dur_m.isdigit() and int(dur_m) > 0) else f"{dur_h}h"
    elif dur_mins.isdigit() and int(dur_mins) > 0:
        dur_str = f"{dur_mins} min"
    meta_parts = [x for x in (yr, genre, dur_str) if x]
    meta = "  ·  ".join(meta_parts)

    rating = (xbmc.getInfoLabel(f"{p}.Rating") or "").strip()
    if rating in ("0", "0.0", "0.00"):
        rating = ""

    res = _norm_res(xbmc.getInfoLabel(f"{p}.VideoResolution"))
    hdr = _norm_hdr(xbmc.getInfoLabel(f"{p}.HdrType"))
    vcodec = _norm_vcodec(xbmc.getInfoLabel(f"{p}.VideoCodec"))
    acodec = _norm_acodec(xbmc.getInfoLabel(f"{p}.AudioCodec"))
    ach = _norm_ach(xbmc.getInfoLabel(f"{p}.AudioChannels"))

    is_resumable = xbmc.getCondVisibility(f"{p}.IsResumable")
    play_label = xbmc.getLocalizedString(13404) if is_resumable else xbmc.getLocalizedString(208)
    play_path = (xbmc.getInfoLabel(f"{p}.FileNameAndPath") or "").strip()

    updates = {
        "ms_hero_title": title,
        "ms_hero_clearlogo": clearlogo,
        "ms_hero_fanart": fanart,
        "ms_hero_plot": plot,
        "ms_hero_meta": meta,
        "ms_hero_rating": rating,
        "ms_hero_res": res,
        "ms_hero_hdr": hdr,
        "ms_hero_vcodec": vcodec,
        "ms_hero_acodec": acodec,
        "ms_hero_ach": ach,
        "ms_hero_play_label": play_label,
        "ms_hero_play_path": play_path,
    }
    for k, v in updates.items():
        if home_win.getProperty(k) != v:
            home_win.setProperty(k, v)


def _resolve_active_artwork(in_home: bool) -> str:
    """MS-13.5L §6: Resolve strictly the active media FANART (never poster/thumb fallback!) 1:1 with displayed backdrop."""
    if in_home:
        cid = _resolve_home_hero_cid()
        if cid:
            art = (
                xbmc.getInfoLabel(f"Container({cid}).ListItem.Art(fanart)")
                or xbmc.getInfoLabel(f"Container({cid}).ListItem.Art(tvshow.fanart)")
            )
            return art.strip() if art else ""
        return ""
    if xbmc.getCondVisibility("ListItem.IsParentFolder"):
        return ""
    art = (
        xbmc.getInfoLabel("ListItem.Art(fanart)")
        or xbmc.getInfoLabel("ListItem.Art(tvshow.fanart)")
    )
    return art.strip() if art else ""


def _resolve_active_clearlogo(in_home: bool) -> str:
    if in_home:
        cid = _resolve_home_hero_cid()
        if cid:
            return (xbmc.getInfoLabel(f"Container({cid}).ListItem.Art(clearlogo)") or "").strip()
        return ""
    return xbmc.getInfoLabel("ListItem.Art(clearlogo)")


def _extract_plugin_addon_id(path: str) -> str:
    if not path or not path.lower().startswith("plugin://"):
        return ""
    rest = path[9:]
    return rest.split("/", 1)[0].split("?", 1)[0].strip()


def _sync_widget_addon_availability(home_win) -> None:
    """MS-13.5M.3: Disable plugin:// Home widget slots whose backing add-on is removed or disabled."""
    checked = {}
    for idx in range(1, 9):
        path = (xbmc.getInfoLabel(f"Skin.String(ms_h{idx}_path)") or "").strip()
        addon_id = _extract_plugin_addon_id(path)
        prop = f"ms_h{idx}_addon_off"
        if not addon_id:
            if home_win.getProperty(prop):
                home_win.clearProperty(prop)
            continue
        if addon_id not in checked:
            if not xbmc.getCondVisibility(f"System.HasAddon({addon_id})"):
                checked[addon_id] = False
            else:
                res = _rpc("Addons.GetAddonDetails", {"addonid": addon_id, "properties": ["enabled"]})
                addon_info = (res.get("result") or {}).get("addon") or {}
                checked[addon_id] = bool(addon_info.get("enabled", False))
        if checked[addon_id]:
            if home_win.getProperty(prop):
                home_win.clearProperty(prop)
        else:
            if home_win.getProperty(prop) != "1":
                home_win.setProperty(prop, "1")


def _evaluate_logo_verdict(raw_url: str) -> str:
    """MS-13.5d §26 Full Logo Verdict: evaluates availability, dimensions, aspect ratio, transparency, ink coverage & OLED luma.
    Returns: 'ok' (crisp transparent logo), 'halo' (dark logo needs soft halo), or 'text' (unsuitable -> fallback to text title).
    Works with PIL or pure-Python PNG stdlib fallback (Android TV without Pillow).
    """
    if not raw_url:
        return "text"
    data = _read_artwork_bytes(raw_url)
    if not data:
        return "ok"  # remote/uncached not yet fetched -> don't force text prematurely
    w = h = 0
    rgba_samples = []
    if HAS_PIL:
        try:
            im = Image.open(io.BytesIO(data))
            w, h = im.size
            if w < 120 or h < 32:
                return "text"
            if (w / max(1.0, float(h))) < 1.22:
                return "text"
            im = im.convert("RGBA")
            im.thumbnail((64, 64))
            raw = im.tobytes()
            for i in range(0, len(raw), 4):
                rgba_samples.append((raw[i], raw[i + 1], raw[i + 2], raw[i + 3]))
        except Exception:
            return "ok"
    elif data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 33:
        # Pure-Python PNG header check (dimensions, aspect, RGBA transparency)
        try:
            w, h, bdepth, ctype = struct.unpack(">IIBB", data[16:26])
            if w < 120 or h < 32 or (w / max(1.0, float(h))) < 1.22:
                return "text"
            if ctype not in (4, 6):  # opaque non-alpha PNG banner
                return "text"
            # Sample pixels via _decode_png_rgb for rough luma if needed
            rgb = _decode_png_rgb(data)
            if rgb:
                dark = sum(1 for r, g, b in rgb if (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0 < 0.24)
                return "halo" if (dark / len(rgb)) > 0.55 else "ok"
            return "ok"
        except Exception:
            return "ok"
    else:
        return "ok"

    total = len(rgba_samples)
    if not total:
        return "text"
    transparent = 0
    vis_w = 0.0
    dark_w = 0.0
    for r, g, b, a in rgba_samples:
        if a < 40:
            transparent += 1
            continue
        wf = a / 255.0
        vis_w += wf
        luma = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
        if luma < 0.24:
            dark_w += wf
    # Reject opaque solid banners (< 6% transparent) or nearly empty/excessive-margin logos (< 2.5% ink)
    if (transparent / total) < 0.06 or (vis_w / total) < 0.025:
        return "text"
    if vis_w > 0 and (dark_w / vis_w) > 0.55:
        return "halo"
    return "ok"


def _parse_hhmm(s: str):
    s = (s or "").strip()
    if not s:
        return None
    try:
        parts = s.replace("AM", "").replace("PM", "").strip().split(":")
        h, m = int(parts[0]), int(parts[1][:2])
        if "PM" in s.upper() and h < 12:
            h += 12
        elif "AM" in s.upper() and h == 12:
            h = 0
        return h * 60 + m
    except Exception:
        return None


def _update_canvas_auto(win) -> None:
    mode = (xbmc.getInfoLabel("Skin.String(ms_canvas_mode)") or "").strip().lower()
    if mode != "auto":
        return
    now_dt = datetime.datetime.now()
    cur_m = now_dt.hour * 60 + now_dt.minute
    sr = _parse_hhmm(xbmc.getInfoLabel("Weather.Data(Today.Sunrise)") or xbmc.getInfoLabel("Window(Weather).Property(Today.Sunrise)"))
    ss = _parse_hhmm(xbmc.getInfoLabel("Weather.Data(Today.Sunset)") or xbmc.getInfoLabel("Window(Weather).Property(Today.Sunset)"))
    if sr is None or ss is None:
        sr, ss = 7 * 60, 19 * 60
    is_day = sr <= cur_m < ss
    win.setProperty("ms_canvas_auto_soft", "1" if is_day else "0")


def _rpc(method: str, params=None):
    payload = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        payload["params"] = params
    try:
        return json.loads(xbmc.executeJSONRPC(json.dumps(payload)))
    except Exception:
        return {}


def _load_local_catalog():
    items = []
    movie_lbl = _loc(31003, "Movies")
    tv_lbl = _loc(31004, "TV Shows")
    movies = _rpc("VideoLibrary.GetMovies", {"properties": ["year", "file"]}).get("result", {}).get("movies", [])
    for m in movies:
        t = (m.get("label") or "").strip()
        if t:
            yr = str(m.get("year") or "")
            items.append((t, t.lower(), f"{movie_lbl}{(' · ' + yr) if yr else ''}", "movie", str(m.get("movieid", "")), m.get("file", "")))
    shows = _rpc("VideoLibrary.GetTVShows", {"properties": ["year"]}).get("result", {}).get("tvshows", [])
    for s in shows:
        t = (s.get("label") or "").strip()
        if t:
            yr = str(s.get("year") or "")
            items.append((t, t.lower(), f"{tv_lbl}{(' · ' + yr) if yr else ''}", "tvshow", str(s.get("tvshowid", "")), ""))
    items.sort(key=lambda x: x[1])
    return items


def _parse_unique_chapter_pcts(raw_chaps: str):
    """Parse Kodi Player.Chapters ranges ('0.0,16.66,16.66,33.32,33.32,...') into distinct 1-based chapter start percentages."""
    pcts = []
    if not raw_chaps:
        return pcts
    for tok in raw_chaps.split(","):
        tok = tok.strip()
        if not tok:
            continue
        try:
            v = float(tok)
        except ValueError:
            continue
        if not pcts or (v - pcts[-1]) > 0.01:
            pcts.append(v)
    return pcts


class MSMonitor(xbmc.Monitor):
    """Persistent zero-polling Kodi Monitor with race-free coalesced rapid Chapter Stepper (MS-13.5e §8)."""

    def __init__(self, home_win):
        super().__init__()
        self._home_win = home_win
        self._chap_lock = threading.Lock()
        self._chap_tgt = 0
        self._chap_ts = 0.0
        self._chap_timer = None

    def _commit_chapter_seek(self, target_ch: int, tot_ch: int, direction: str) -> None:
        player = xbmc.Player()
        if not player.isPlayingVideo():
            return
        pcts = _parse_unique_chapter_pcts((xbmc.getInfoLabel("Player.Chapters") or "").strip())
        try:
            total_sec = float(player.getTotalTime() or 0.0)
        except Exception:
            total_sec = 0.0
        if total_sec > 1.0 and len(pcts) >= target_ch:
            pct = max(0.0, min(99.5, pcts[target_ch - 1]))
            target_sec = (pct / 100.0) * total_sec
            if target_ch > 1:
                target_sec = min(total_sec - 0.5, target_sec + 0.30)
            try:
                player.seekTime(target_sec)
                xbmc.log(f"[MS-CHAP] seek ch={target_ch}/{tot_ch} pct={pct:.2f}% sec={target_sec:.2f}", xbmc.LOGINFO)
                return
            except Exception as exc:
                xbmc.log(f"[MS-CHAP] seekTime failed: {exc}", xbmc.LOGWARNING)
        xbmc.executebuiltin("Action(ChapterOrBigStepForward)" if direction == "next" else "Action(ChapterOrBigStepBack)")

    def _handle_chapter_step(self, direction: str) -> None:
        player = xbmc.Player()
        if not player.isPlayingVideo():
            return
        try:
            cur_ch = int(xbmc.getInfoLabel("Player.Chapter") or "0")
            tot_ch = int(xbmc.getInfoLabel("Player.ChapterCount") or "0")
        except ValueError:
            cur_ch, tot_ch = 0, 0
        if tot_ch <= 1:
            xbmc.executebuiltin("PlayerControl(Next)" if direction == "next" else "PlayerControl(Previous)")
            return

        now = time.monotonic()
        with self._chap_lock:
            if self._chap_timer is not None:
                self._chap_timer.cancel()
                self._chap_timer = None
            base_ch = cur_ch if cur_ch >= 1 else 1
            if self._chap_tgt and (now - self._chap_ts) < 2.8 and 1 <= self._chap_tgt <= tot_ch:
                base_ch = self._chap_tgt

            if direction == "next":
                if base_ch >= tot_ch:
                    self._chap_tgt = 0
                    self._chap_ts = 0.0
                    self._home_win.clearProperty("ms_chap_tgt")
                    xbmc.executebuiltin("PlayerControl(Next)")
                    return
                target_ch = base_ch + 1
            else:
                if base_ch <= 1:
                    self._chap_tgt = 1
                    self._chap_ts = now
                    self._home_win.setProperty("ms_chap_tgt", "1")
                    self._chap_timer = threading.Timer(0.14, self._commit_chapter_seek, args=(1, tot_ch, direction))
                    self._chap_timer.daemon = True
                    self._chap_timer.start()
                    return
                target_ch = base_ch - 1

            self._chap_tgt = target_ch
            self._chap_ts = now
            self._home_win.setProperty("ms_chap_tgt", str(target_ch))
            self._chap_timer = threading.Timer(0.14, self._commit_chapter_seek, args=(target_ch, tot_ch, direction))
            self._chap_timer.daemon = True
            self._chap_timer.start()

    def onNotification(self, sender, method, data):
        if sender != SKIN_ID:
            return
        m = (method or "").lower()
        if m.endswith("chapter_next"):
            self._handle_chapter_step("next")
        elif m.endswith("chapter_prev"):
            self._handle_chapter_step("prev")


def main() -> None:
    _init_sidebar_style_default()
    _migrate_legacy_home_titles()
    home_win = xbmcgui.Window(10000)
    prev = home_win.getProperty(PROP_ALIVE)
    if prev:
        try:
            if time.monotonic() - float(prev) < 6.0:
                return
        except Exception:
            pass

    monitor = MSMonitor(home_win)
    player = xbmc.Player()

    # Load persisted hue & logo verdict caches (LRU)
    hue_cache = OrderedDict()
    logo_cache = OrderedDict()
    cache_path = xbmcvfs.translatePath(BIAS_CACHE_FILE)
    logo_cache_path = xbmcvfs.translatePath(LOGO_CACHE_FILE)
    try:
        if os.path.isfile(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                for k, v in json.load(f).items():
                    if isinstance(v, list) and len(v) == 2:
                        hue_cache[k] = (float(v[0]), float(v[1]))
                    elif v is None:
                        hue_cache[k] = None
    except Exception:
        pass
    try:
        if os.path.isfile(logo_cache_path):
            with open(logo_cache_path, "r", encoding="utf-8") as f:
                for k, v in json.load(f).items():
                    if v in ("ok", "halo", "text"):
                        logo_cache[k] = v
    except Exception:
        pass
    cache_dirty = False
    logo_dirty = False
    last_cache_save = time.monotonic()

    last_key = None
    last_change = 0.0
    last_hb = 0.0
    last_auto_check = 0.0
    last_weather_check = 0.0
    last_addon_check = 0.0
    last_widget_refresh = time.monotonic()
    bias_slot = "A"
    pending_art = ""
    pending_art_ts = 0.0
    applied_key = None
    last_logo = ""
    kb_catalog = None
    kb_last_q = None

    # Immediate weather normalization and widget add-on availability check on start
    _update_weather_normalized(home_win)
    _sync_widget_addon_availability(home_win)

    try:
        while not monitor.abortRequested():
            now = time.monotonic()
            if now - last_hb >= 5.0:
                if xbmc.getSkinDir() != SKIN_ID:
                    break
                home_win.setProperty(PROP_ALIVE, str(now))
                last_hb = now

            if now - last_auto_check >= 300.0:
                _update_canvas_auto(home_win)
                last_auto_check = now

            if now - last_addon_check >= 30.0:
                _sync_widget_addon_availability(home_win)
                last_addon_check = now

            # Clear temporary layout-bump flag after 4 seconds so empty rows collapse cleanly
            _bump_ts = home_win.getProperty("ms_h_bump")
            if _bump_ts:
                try:
                    if time.time() - float(_bump_ts) >= 4.0:
                        home_win.clearProperty("ms_h_bump")
                except ValueError:
                    home_win.clearProperty("ms_h_bump")

            # Gentle 15-minute refresh for enabled plugin:// Home widgets (only while idle on Home)
            if now - last_widget_refresh >= 900.0:
                if xbmc.getCondVisibility("Window.IsActive(home) + !Player.HasVideo"):
                    has_ext = False
                    for _i in range(1, 9):
                        if xbmc.getCondVisibility(f"Skin.HasSetting(ms_h{_i}_hide)"):
                            continue
                        if home_win.getProperty(f"ms_h{_i}_addon_off") == "1":
                            continue
                        _p = (xbmc.getInfoLabel(f"Skin.String(ms_h{_i}_path)") or "").strip()
                        if _p.lower().startswith("plugin://"):
                            has_ext = True
                            break
                    if has_ext:
                        xbmc.executebuiltin("Container.Refresh")
                last_widget_refresh = now

            # Zero overhead during video playback (4K HDR / Dolby Vision)
            if player.isPlayingVideo():
                if last_key is not None:
                    _clear_pos(home_win)
                    last_key = None
                if applied_key is not None or home_win.getProperty("ms_bias_valid"):
                    applied_key = None
                    pending_art = ""
                    _clear_bias(home_win)
                if monitor.waitForAbort(2.5):
                    break
                continue

            # Weather IT normalizer (cheap check every 15s, or every 2s while Weather window is open)
            in_weather = xbmc.getCondVisibility("Window.IsActive(weather)")
            if (now - last_weather_check) >= (2.0 if in_weather else 15.0):
                _update_weather_normalized(home_win)
                last_weather_check = now

            # Live Local Keyboard Autocomplete (ONLY while virtualkeyboard is visible AND not inside a plugin:// add-on!)
            if xbmc.getCondVisibility("Window.IsVisible(virtualkeyboard) + !String.StartsWith(Container.FolderPath,plugin://)"):
                if kb_catalog is None:
                    kb_catalog = _load_local_catalog()
                q = (xbmc.getInfoLabel("Control.GetLabel(312).index(1)") or "").strip()
                if q != kb_last_q:
                    kb_last_q = q
                    ql = q.lower()
                    matches = []
                    if not ql:
                        rec_raw = xbmc.getInfoLabel("Skin.String(ms_recent_searches)") or ""
                        recs = [r for r in rec_raw.split("|") if r]
                        if recs:
                            home_win.setProperty("ms_kb_header", _loc(31212, "Recent searches"))
                            for r in recs[:10]:
                                hit = next((c for c in kb_catalog if c[1] == r.lower()), None)
                                if hit:
                                    matches.append(hit)
                                else:
                                    matches.append((r, r.lower(), _loc(31520, "Recent"), "recent", "", ""))
                        else:
                            home_win.setProperty("ms_kb_header", _loc(31206, "Suggestions from local library"))
                            matches = kb_catalog[:10]
                    else:
                        home_win.setProperty("ms_kb_header", f"{_loc(31206, 'Suggestions')}: \"{q}\"")
                        starts = [c for c in kb_catalog if c[1].startswith(ql)]
                        contains = [c for c in kb_catalog if (ql in c[1] and not c[1].startswith(ql))]
                        matches = (starts + contains)[:10]
                    for i in range(1, 11):
                        if i <= len(matches):
                            lbl, _, meta, mt, did, fp = matches[i - 1]
                            home_win.setProperty(f"ms_kb_sug_{i}", lbl)
                            home_win.setProperty(f"ms_kb_meta_{i}", meta)
                            home_win.setProperty(f"ms_kb_type_{i}", mt)
                            home_win.setProperty(f"ms_kb_id_{i}", did)
                            home_win.setProperty(f"ms_kb_file_{i}", fp)
                        else:
                            home_win.clearProperty(f"ms_kb_sug_{i}")
                            home_win.clearProperty(f"ms_kb_meta_{i}")
                if monitor.waitForAbort(0.18):
                    break
                continue
            elif kb_last_q is not None:
                kb_last_q = None

            in_lib = xbmc.getCondVisibility("Window.IsActive(videos)")
            in_home = xbmc.getCondVisibility("Window.IsActive(home)")
            in_info = xbmc.getCondVisibility("Window.IsActive(movieinformation)")
            in_media = in_home or in_lib or in_info

            # 0. MS-13.5M.2/3/5a: Sync active Home Hero metadata + DialogContextMenu properties
            if in_home and not xbmc.getCondVisibility("Window.IsActive(contextmenu)"):
                _sync_home_hero_properties(home_win)
                _focused_cid = 0
                for _cid in (
                    501, 511, 521, 502, 512, 522, 503, 513, 523,
                    504, 514, 524, 505, 515, 525, 506, 516, 526,
                    507, 517, 527, 508, 518, 528,
                ):
                    if xbmc.getCondVisibility(f"Control.HasFocus({_cid})"):
                        _focused_cid = _cid
                        break
                if _focused_cid:
                    _t = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Title") or xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Label") or "").strip()
                    if _t:
                        _art = (
                            xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Art(poster)")
                            or xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Art(season.poster)")
                            or xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Art(tvshow.poster)")
                            or xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Art(thumb)")
                            or xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Art(fanart)")
                            or xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Art(icon)")
                            or xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Icon")
                            or ""
                        ).strip()
                        _yr = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Year") or "").strip()
                        _dur = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Duration(mins)") or "").strip()
                        _tv = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.TVShowTitle") or "").strip()
                        _dbtype = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.DBType") or "").strip()
                        if _dbtype == "episode" and _tv:
                            _s = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Season") or "").strip()
                            _e = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Episode") or "").strip()
                            _meta = f"{_tv} · S{_s}E{_e}" if (_s and _e) else _tv
                        else:
                            _parts = []
                            if _yr:
                                _parts.append(_yr)
                            if _dur and _dur.isdigit() and int(_dur) > 0:
                                _parts.append(f"{_dur} min")
                            _meta = " · ".join(_parts)
                        _watch = ""
                        if _dbtype == "tvshow":
                            _we = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Property(WatchedEpisodes)") or "").strip()
                            _te = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.Property(TotalEpisodes)") or "").strip()
                            if _te:
                                _watch = f"{_we}/{_te}"
                        elif xbmc.getCondVisibility(f"Container({_focused_cid}).ListItem.IsResumable"):
                            _pct = (xbmc.getInfoLabel(f"Container({_focused_cid}).ListItem.PercentPlayed") or "").strip()
                            _watch = f"{_loc(31420, 'In progress')} ({_pct}%)" if _pct else _loc(31420, "In progress")
                        elif xbmc.getCondVisibility(f"Integer.IsGreater(Container({_focused_cid}).ListItem.PlayCount,0)"):
                            _watch = _loc(31421, "Watched")
                        elif _dbtype:
                            _watch = _loc(31422, "Unwatched")
                        if home_win.getProperty("ms_cm_title") != _t:
                            home_win.setProperty("ms_cm_title", _t)
                        if home_win.getProperty("ms_cm_art") != _art:
                            home_win.setProperty("ms_cm_art", _art)
                        if home_win.getProperty("ms_cm_meta") != _meta:
                            home_win.setProperty("ms_cm_meta", _meta)
                        if home_win.getProperty("ms_cm_watch") != _watch:
                            home_win.setProperty("ms_cm_watch", _watch)

            # 1. Library position tracking
            if in_lib:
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
                            _clear_pos(home_win)
                        elif num == 1:
                            home_win.setProperty(PROP_TEXT, "1 / 1 · 100%")
                            home_win.setProperty(PROP_PCT, "100")
                        else:
                            c = max(1, min(cur if cur > 0 else 1, num))
                            pct = max(1, min(100, int(round((c * 100.0) / num))))
                            home_win.setProperty(PROP_TEXT, f"{c} / {num} · {pct}%")
                            home_win.setProperty(PROP_PCT, str(pct))
            elif last_key is not None:
                _clear_pos(home_win)
                last_key = None

            # 2. Dual-Slot A/B Dynamic Bias Light & Logo Verdict (strictly media windows with valid fanart!)
            if in_media and not xbmc.getCondVisibility("Skin.HasSetting(ms_perf_light)"):
                # MS-13.5d §26: Full Logo Verdict (ok / halo / text fallback, persisted JSON cache!)
                logo_raw = _resolve_active_clearlogo(in_home)
                if logo_raw != last_logo:
                    last_logo = logo_raw
                    if not logo_raw:
                        home_win.clearProperty("ms_logo_halo")
                        home_win.clearProperty("ms_logo_fallback")
                    else:
                        if logo_raw in logo_cache:
                            verdict = logo_cache[logo_raw]
                            logo_cache.move_to_end(logo_raw)
                        else:
                            verdict = _evaluate_logo_verdict(logo_raw)
                            logo_cache[logo_raw] = verdict
                            if len(logo_cache) > CACHE_MAX:
                                logo_cache.popitem(last=False)
                            logo_dirty = True
                        if verdict == "halo":
                            home_win.setProperty("ms_logo_halo", "1")
                            home_win.clearProperty("ms_logo_fallback")
                        elif verdict == "text":
                            home_win.clearProperty("ms_logo_halo")
                            home_win.setProperty("ms_logo_fallback", "1")
                        else:
                            home_win.clearProperty("ms_logo_halo")
                            home_win.clearProperty("ms_logo_fallback")

                # Dynamic Bias Light (debounced 0.20s, strictly fanart, immediate clear on empty/missing fanart!)
                if xbmc.getCondVisibility("Skin.HasSetting(ms_dynamic_artwork_accent)"):
                    empty_lib = in_lib and not in_info and xbmc.getCondVisibility("Integer.IsEqual(Container.NumItems,0) + !Integer.IsGreater(Container(5501).NumItems,0)")
                    art_raw = "" if empty_lib else _resolve_active_artwork(in_home)
                    glow_lvl = (xbmc.getInfoLabel("Skin.String(ms_glow_intensity)") or "50").strip() or "50"
                    if not art_raw:
                        if applied_key is not None or pending_art or home_win.getProperty("ms_bias_valid"):
                            applied_key = None
                            pending_art = ""
                            _clear_bias(home_win)
                    else:
                        if art_raw != pending_art:
                            pending_art = art_raw
                            pending_art_ts = now
                            last_change = now
                        cur_key = (art_raw, glow_lvl)
                        if cur_key != applied_key and (now - pending_art_ts) >= 0.20:
                            applied_key = cur_key
                            if art_raw in hue_cache:
                                hues = hue_cache[art_raw]
                                hue_cache.move_to_end(art_raw)
                            else:
                                data = _read_artwork_bytes(art_raw)
                                hues = _extract_bias_hues_from_bytes(data)
                                xbmc.log(f"[MS-BIAS] pil={HAS_PIL} bytes={len(data)} hues={hues} art={art_raw[:80]}", xbmc.LOGINFO)
                                if data:
                                    hue_cache[art_raw] = hues
                                    if len(hue_cache) > CACHE_MAX:
                                        hue_cache.popitem(last=False)
                                    cache_dirty = True
                            c1, c2 = _hues_to_argb_pair(hues, glow_lvl)
                            if c1:
                                nxt_slot = "B" if bias_slot == "A" else "A"
                                pref = "ms_bias_b" if nxt_slot == "B" else "ms_bias_a"
                                home_win.setProperty(pref + "1", c1)
                                home_win.setProperty(pref + "2", c2 or c1)
                                home_win.setProperty("ms_bias_slot", nxt_slot)
                                home_win.setProperty("ms_bias_valid", "1")
                                bias_slot = nxt_slot
                            else:
                                _clear_bias(home_win)
                elif applied_key is not None or home_win.getProperty("ms_bias_valid"):
                    applied_key = None
                    pending_art = ""
                    _clear_bias(home_win)
            else:
                if applied_key is not None or pending_art or home_win.getProperty("ms_bias_valid"):
                    applied_key = None
                    pending_art = ""
                    _clear_bias(home_win)

            if (cache_dirty or logo_dirty) and (now - last_cache_save) >= 120.0:
                try:
                    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                    if cache_dirty:
                        with open(cache_path, "w", encoding="utf-8") as f:
                            json.dump(hue_cache, f)
                        cache_dirty = False
                    if logo_dirty:
                        with open(logo_cache_path, "w", encoding="utf-8") as f:
                            json.dump(logo_cache, f)
                        logo_dirty = False
                    last_cache_save = now
                except Exception:
                    pass

            if not in_lib and not in_home:
                delay = 1.25
            else:
                idle = now - last_change
                delay = 0.12 if idle < 1.2 else (0.45 if idle < 6.0 else 1.50)

            if monitor.waitForAbort(delay):
                break
    finally:
        if cache_dirty or logo_dirty:
            try:
                os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                if cache_dirty:
                    with open(cache_path, "w", encoding="utf-8") as f:
                        json.dump(hue_cache, f)
                if logo_dirty:
                    with open(logo_cache_path, "w", encoding="utf-8") as f:
                        json.dump(logo_cache, f)
            except Exception:
                pass
        if not monitor.abortRequested():
            _clear_pos(home_win)
            home_win.clearProperty(PROP_ALIVE)
        del player
        del monitor
        del home_win


if __name__ == "__main__":
    main()
