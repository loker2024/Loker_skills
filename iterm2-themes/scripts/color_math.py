#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
iTerm2 配色的颜色数学工具。

三个核心能力：
  1. contrast()       WCAG 2.1 对比度 —— 判「在背景上够不够亮」
  2. delta_e()        CIE76 色差 —— 判「两个颜色会不会看混」（亮度对比度测不出色相差异）
  3. force_contrast() / separate_from()
                      保持色相与饱和度、只调明度，二分搜索到「刚好达标」

设计要点：调整方向由背景亮度唯一决定（深底提亮、浅底压暗），
这样调整只会抬高对比度，永远不会把已达标颜色推出标准。
"""

import colorsys
import math

AA_NORMAL = 4.5    # WCAG 2.1 AA 正文
AAA_NORMAL = 7.0   # WCAG 2.1 AAA 正文
DE_NEAR = 12.0     # CIE76 色差：低于此值视为视觉接近
DE_TARGET = 14.0   # 同色相两版本推荐的分离目标


# ------------------------------------------------------------ 基础转换

def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(h):
    r, g, b = hex_to_rgb(h)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def is_dark(hex_bg):
    """背景是否属于深色。决定明度调整方向。"""
    return luminance(hex_bg) <= 0.5


# ------------------------------------------------------------ 对比度

def contrast(a, b):
    """WCAG 2.1 对比度，1.0 ~ 21.0。"""
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def verdict(ratio):
    if ratio >= AAA_NORMAL:
        return "AAA"
    if ratio >= AA_NORMAL:
        return "AA"
    if ratio >= 3.0:
        return "仅大字号"
    return "不达标"


# ------------------------------------------------------------ CIE76 色差

def hex_to_lab(h):
    r, g, b = [c / 255.0 for c in hex_to_rgb(h)]
    r = r / 12.92 if r <= 0.04045 else ((r + 0.055) / 1.055) ** 2.4
    g = g / 12.92 if g <= 0.04045 else ((g + 0.055) / 1.055) ** 2.4
    b = b / 12.92 if b <= 0.04045 else ((b + 0.055) / 1.055) ** 2.4
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    y = (r * 0.2126 + g * 0.7152 + b * 0.0722) / 1.00000
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else (7.787 * t + 16 / 116)

    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def delta_e(h1, h2):
    """CIE76 色差。<1 不可辨，<12 视觉接近，>11 明显不同。"""
    l1, a1, b1 = hex_to_lab(h1)
    l2, a2, b2 = hex_to_lab(h2)
    return math.sqrt((l1 - l2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2)


# ------------------------------------------------------------ 明度调整

def _lightness(h):
    r, g, b = [c / 255.0 for c in hex_to_rgb(h)]
    return colorsys.rgb_to_hls(r, g, b)[1]


def shift_lightness(h, target_l):
    """保持 H 与 S，把 HSL 明度设为 target_l。"""
    r, g, b = [c / 255.0 for c in hex_to_rgb(h)]
    hh, _, ss = colorsys.rgb_to_hls(r, g, b)
    r2, g2, b2 = colorsys.hls_to_rgb(hh, target_l, ss)
    return rgb_to_hex((r2 * 255, g2 * 255, b2 * 255))


def force_contrast(fg, bg, min_ratio=AA_NORMAL):
    """调整 fg 的明度，使其在 bg 上达到 min_ratio。

    返回 (新颜色, 明度变化量)。已经达标则原样返回。
    """
    if contrast(bg, fg) >= min_ratio:
        return fg, 0.0

    darken = not is_dark(bg)
    orig = _lightness(fg)
    lo, hi = (0.0, orig) if darken else (orig, 1.0)

    best = fg
    for _ in range(40):
        mid = (lo + hi) / 2
        cand = shift_lightness(fg, mid)
        if contrast(bg, cand) >= min_ratio:
            best = cand
            if darken:
                lo = mid      # 能更接近原色
            else:
                hi = mid
        else:
            if darken:
                hi = mid
            else:
                lo = mid

    return best, (_lightness(best) - orig)


def separate_from(target, ref, bg, min_de=DE_TARGET, min_ratio=AA_NORMAL):
    """把 target 的明度推离 ref，直到色差达标 —— 取**刚好达标**的位置。

    不是最大化色差：最大化会一路推到纯黑或纯白，把颜色毁掉。
    推到极限仍不达标就放弃调整，宁可不动也不破坏达标性。
    """
    if delta_e(target, ref) >= min_de:
        return target, 0.0

    brighten = is_dark(bg)
    orig = _lightness(target)
    extreme = 1.0 if brighten else 0.0

    def at(t):
        return shift_lightness(target, orig + t * (extreme - orig))

    far = at(1.0)
    if delta_e(far, ref) < min_de or contrast(bg, far) < min_ratio:
        return target, 0.0

    lo_t, hi_t = 0.0, 1.0
    for _ in range(40):
        mid = (lo_t + hi_t) / 2
        cand = at(mid)
        if delta_e(cand, ref) >= min_de and contrast(bg, cand) >= min_ratio:
            hi_t = mid        # 达标了，少移一点
        else:
            lo_t = mid
    best = at(hi_t)

    return best, (_lightness(best) - orig)


# ------------------------------------------------------------ 批量校验

def audit(palette, bg, exempt=(0, 8)):
    """校验 16 色板。返回 (问题列表, 颜色对接近提示)。

    exempt: 豁免下标（ANSI 0 黑 / ANSI 8 亮黑按设计贴合背景）。
    """
    problems = []
    for i, c in enumerate(palette):
        if i in exempt:
            continue
        r = contrast(bg, c)
        if r < AA_NORMAL:
            problems.append("ANSI %d (%s) 对背景 %.2f:1，低于 AA" % (i, c, r))

    near = []
    for i in range(len(palette)):
        if i in exempt:
            continue
        for j in range(i + 1, len(palette)):
            if j in exempt:
                continue
            d = delta_e(palette[i], palette[j])
            if d < DE_NEAR:
                near.append((i, palette[i], j, palette[j], d))
    return problems, near
