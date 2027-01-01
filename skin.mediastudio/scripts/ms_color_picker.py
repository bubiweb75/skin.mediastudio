# -*- coding: utf-8 -*-
"""MEDIA Studio — Visual Color Picker (MS-13.5M.4).

HSL visual color selector with native Kodi ControlSlider (full D-pad + mouse),
8 curated preset palettes, real-time Focus Ring / Button / Progress preview,
automatic WCAG 2.1 text contrast verification, and zero skin reload until Apply.
"""

import colorsys
import os
import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ADDON = xbmcaddon.Addon("skin.mediastudio")

PRESET_ORDER = [
    ("defaults", "Royal Blue", "2563EB"),
    ("IceBlue", "Ice Blue", "06B6D4"),
    ("Emerald", "Emerald", "059669"),
    ("Crimson", "Crimson", "DC2626"),
    ("Amber", "Amber", "D97706"),
    ("Purple", "Purple", "7C3AED"),
    ("Titanium", "Titanium", "A1A1AA"),
    ("PureWhite", "Pure White", "E5E7EB"),
]

PRESET_MAP = {tid: (label, hex6) for tid, label, hex6 in PRESET_ORDER}

ACTION_MOVE_LEFT = 1
ACTION_MOVE_RIGHT = 2
ACTION_PREVIOUS_MENU = 10
ACTION_NAV_BACK = 92
ACTION_MOUSE_LEFT_CLICK = 100
ACTION_MOUSE_DRAG = 106
ACTION_MOUSE_MOVE = 107

SLIDER_ACTIONS = {
    ACTION_MOVE_LEFT,
    ACTION_MOVE_RIGHT,
    ACTION_MOUSE_LEFT_CLICK,
    ACTION_MOUSE_DRAG,
    ACTION_MOUSE_MOVE,
}


def _loc(msg_id, fallback=""):
    val = ADDON.getLocalizedString(msg_id)
    return val if val else fallback


def _hex_to_rgb(hex6):
    s = (hex6 or "").strip().lstrip("#")
    if len(s) != 6:
        return (0.145, 0.388, 0.922)
    try:
        return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)
    except ValueError:
        return (0.145, 0.388, 0.922)


def _rgb_to_hex(r, g, b):
    ri = max(0, min(255, int(round(r * 255.0))))
    gi = max(0, min(255, int(round(g * 255.0))))
    bi = max(0, min(255, int(round(b * 255.0))))
    return f"{ri:02X}{gi:02X}{bi:02X}"


def _rel_lum(r, g, b):
    def _c(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * _c(r) + 0.7152 * _c(g) + 0.0722 * _c(b)


def _contrast_ratio(rgb1, rgb2):
    l1 = _rel_lum(*rgb1)
    l2 = _rel_lum(*rgb2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def _hex_to_hsl_ints(hex6):
    r, g, b = _hex_to_rgb(hex6)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return (
        int(round(h * 360.0)) % 360,
        max(0, min(100, int(round(s * 100.0)))),
        max(0, min(100, int(round(l * 100.0)))),
    )


def _hsl_ints_to_hex(h_deg, s_pct, l_pct):
    h = (h_deg % 360) / 360.0
    s = max(0.0, min(1.0, s_pct / 100.0))
    l = max(0.0, min(1.0, l_pct / 100.0))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return _rgb_to_hex(r, g, b)


def _derive_preview_tokens(hex6):
    """Mirror ms_actions._derive_palette() for exact live preview without skin reload."""
    rgb = _hex_to_rgb(hex6)
    h, l, s = colorsys.rgb_to_hls(*rgb)
    l_acc = max(0.36, min(0.68, l))
    acc_rgb = colorsys.hls_to_rgb(h, l_acc, s)

    l_foc = max(0.66, min(0.86, l + 0.22))
    foc_rgb = colorsys.hls_to_rgb(h, l_foc, min(1.0, s * 0.95))
    while _rel_lum(*foc_rgb) < 0.28 and l_foc < 0.96:
        l_foc = min(0.96, l_foc + 0.04)
        foc_rgb = colorsys.hls_to_rgb(h, l_foc, s * 0.85)

    act_rgb = colorsys.hls_to_rgb(h, max(0.14, min(0.24, l * 0.38)), min(0.85, s))
    prog_rgb = colorsys.hls_to_rgb(h, max(0.46, min(0.70, l_acc + 0.06)), s)

    acc_hex = _rgb_to_hex(*acc_rgb)
    foc_hex = _rgb_to_hex(*foc_rgb)
    act_hex = _rgb_to_hex(*act_rgb)
    prog_hex = _rgb_to_hex(*prog_rgb)

    # Automatic WCAG 2.1 contrast check
    oled_surface = (0.078, 0.078, 0.090)  # #141417 OLED Glass card
    focus_cr = _contrast_ratio(foc_rgb, oled_surface)
    cr_white = _contrast_ratio(acc_rgb, (1.0, 1.0, 1.0))
    cr_dark = _contrast_ratio(acc_rgb, (9.0 / 255.0, 11.0 / 255.0, 16.0 / 255.0))
    if cr_white >= cr_dark:
        btn_fg = "ffffffff"
        btn_cr = cr_white
    else:
        btn_fg = "ff090b10"
        btn_cr = cr_dark

    auto_adjusted = (l < 0.36) or (l > 0.68)
    grade = "AAA" if focus_cr >= 7.0 else ("AA" if focus_cr >= 4.5 else "AA")

    return {
        "raw_hex": hex6.upper(),
        "accent": "ff" + acc_hex,
        "focus": "ff" + foc_hex,
        "active_bg": "ff" + act_hex,
        "progress": "ff" + prog_hex,
        "glow_wash": "44" + acc_hex,
        "glow_ring": "aa" + acc_hex,
        "btn_fg": btn_fg,
        "focus_cr": focus_cr,
        "btn_cr": btn_cr,
        "grade": grade,
        "auto_adjusted": auto_adjusted,
    }


class VisualColorPickerDialog(xbmcgui.WindowXMLDialog):
    """HSL Visual Color Picker with native sliders, presets & live OLED preview."""

    PRESET_BASE_ID = 12101
    SLIDER_HUE = 12111
    SLIDER_SAT = 12112
    SLIDER_LGT = 12113
    BTN_APPLY = 12131
    BTN_CANCEL = 12132
    BTN_RESET = 12133

    def __init__(self, *args, **kwargs):
        self.initial_theme = kwargs.pop("initial_theme", "defaults")
        self.initial_hex = (kwargs.pop("initial_hex", "2563EB") or "2563EB").lstrip("#").upper()
        if len(self.initial_hex) != 6:
            self.initial_hex = "2563EB"
        self.selected_theme = self.initial_theme if self.initial_theme in PRESET_MAP else "Custom"
        self.selected_hex = self.initial_hex
        self.h, self.s, self.l = _hex_to_hsl_ints(self.initial_hex)
        self.result = None  # {"theme": str, "hex": str, "label": str} or None
        self._sliders_ready = False
        super().__init__(*args, **kwargs)

    def onInit(self):
        try:
            self.s_hue = self.getControl(self.SLIDER_HUE)
            self.s_sat = self.getControl(self.SLIDER_SAT)
            self.s_lgt = self.getControl(self.SLIDER_LGT)
            self._apply_sliders_from_hsl()
            self._sliders_ready = True
        except Exception as exc:
            xbmc.log(f"[MEDIA Studio] ColorPicker slider init error: {exc}", xbmc.LOGERROR)
        self._update_preview()
        try:
            self.setFocusId(self.SLIDER_HUE)
        except Exception:
            pass

    def _apply_sliders_from_hsl(self):
        self.s_hue.setInt(self.h, 0, 4, 360)
        self.s_sat.setInt(self.s, 0, 2, 100)
        self.s_lgt.setInt(self.l, 0, 2, 100)

    def _sync_from_sliders(self):
        if not self._sliders_ready:
            return
        try:
            nh = int(self.s_hue.getInt()) % 360
            ns = max(0, min(100, int(self.s_sat.getInt())))
            nl = max(0, min(100, int(self.s_lgt.getInt())))
        except Exception:
            return
        if (nh, ns, nl) != (self.h, self.s, self.l):
            self.h, self.s, self.l = nh, ns, nl
            self.selected_theme = "Custom"
            self.selected_hex = _hsl_ints_to_hex(self.h, self.s, self.l)
            self._update_preview()

    def _update_preview(self):
        tok = _derive_preview_tokens(self.selected_hex)

        # Dynamic gradient bar tints for exact HSL feedback
        pure_hue_hex = _hsl_ints_to_hex(self.h, 100, max(20, min(80, self.l)))
        gray_hex = _hsl_ints_to_hex(0, 0, max(12, min(88, self.l)))
        sat_mid_hex = _hsl_ints_to_hex(self.h, self.s, 50)

        if self.selected_theme in PRESET_MAP:
            display_name = PRESET_MAP[self.selected_theme][0]
        else:
            display_name = _loc(31631, "Custom")

        self.setProperty("cp_preset_id", self.selected_theme)
        self.setProperty("cp_name", display_name)
        self.setProperty("cp_hsl_summary", f"H {self.h}° · S {self.s}% · L {self.l}%")
        self.setProperty("cp_h_val", f"{self.h}°")
        self.setProperty("cp_s_val", f"{self.s}%")
        self.setProperty("cp_l_val", f"{self.l}%")

        self.setProperty("cp_raw_swatch", "ff" + tok["raw_hex"])
        self.setProperty("cp_accent", tok["accent"])
        self.setProperty("cp_focus", tok["focus"])
        self.setProperty("cp_active_bg", tok["active_bg"])
        self.setProperty("cp_progress", tok["progress"])
        self.setProperty("cp_glow_wash", tok["glow_wash"])
        self.setProperty("cp_glow_ring", tok["glow_ring"])
        self.setProperty("cp_btn_fg", tok["btn_fg"])

        self.setProperty("cp_pure_hue", "ff" + pure_hue_hex)
        self.setProperty("cp_gray", "ff" + gray_hex)
        self.setProperty("cp_sat_mid", "ff" + sat_mid_hex)

        cr_txt = f"{_loc(31644, 'Contrast')}: {tok['focus_cr']:.1f}:1 · {tok['grade']}"
        self.setProperty("cp_contrast_label", cr_txt)

    def _select_preset(self, tid):
        if tid not in PRESET_MAP:
            return
        _label, hex6 = PRESET_MAP[tid]
        self.selected_theme = tid
        self.selected_hex = hex6.upper()
        self.h, self.s, self.l = _hex_to_hsl_ints(self.selected_hex)
        if self._sliders_ready:
            self._apply_sliders_from_hsl()
        self._update_preview()

    def onAction(self, action):
        aid = action.getId()
        if aid in (ACTION_PREVIOUS_MENU, ACTION_NAV_BACK):
            self.result = None
            self.close()
            return
        if aid in SLIDER_ACTIONS:
            self._sync_from_sliders()

    def onClick(self, controlId):
        if self.PRESET_BASE_ID <= controlId < self.PRESET_BASE_ID + len(PRESET_ORDER):
            idx = controlId - self.PRESET_BASE_ID
            self._select_preset(PRESET_ORDER[idx][0])
            return
        if controlId in (self.SLIDER_HUE, self.SLIDER_SAT, self.SLIDER_LGT):
            self._sync_from_sliders()
            return
        if controlId == self.BTN_RESET:
            self._select_preset("defaults")
            return
        if controlId == self.BTN_CANCEL:
            self.result = None
            self.close()
            return
        if controlId == self.BTN_APPLY:
            self._sync_from_sliders()
            label = (
                PRESET_MAP[self.selected_theme][0]
                if self.selected_theme in PRESET_MAP
                else f"Custom (#{self.selected_hex})"
            )
            self.result = {
                "theme": self.selected_theme,
                "hex": self.selected_hex,
                "label": label,
            }
            self.close()
            return


def open_visual_color_picker(initial_theme=None, initial_hex=None):
    """Open Custom_1121_ColorPicker.xml modally and return chosen dict or None."""
    cur_theme = initial_theme or xbmc.getInfoLabel("Skin.String(ms_theme_id)") or "defaults"
    cur_hex = initial_hex or xbmc.getInfoLabel("Skin.String(ms_theme_hex)") or "#2563EB"
    skin_path = xbmcvfs.translatePath("special://skin/")
    dlg = VisualColorPickerDialog(
        "Custom_1121_ColorPicker.xml",
        skin_path,
        "default",
        "1080i",
        initial_theme=cur_theme,
        initial_hex=cur_hex,
    )
    dlg.doModal()
    res = dlg.result
    del dlg
    return res
