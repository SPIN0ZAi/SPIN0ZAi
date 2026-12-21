#!/usr/bin/env python3
"""
SPIN0ZAi GitHub Profile README & SVG Generator
Zero-dependency Python 3 script (stdlib only).

Design language:
  - Soulaimane's portfolio palette (#000000 / #080202 / #3D0000 / #950101 / #FF0000)
  - Early-2000s PlayStation 2 BIOS / Memory Card minimalism
  - Dark mode (Midnight Black fat PS2) + Light mode (Satin Silver PS2)
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "SPIN0ZAi"
ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
DATA_DIR = ROOT / "data"
README_PATH = ROOT / "README.md"
STATS_PATH = DATA_DIR / "stats.json"

# Tracked public projects whose star counts auto-sync in README.md
TRACKED_REPOS = [
    "nup-extractor",
    "FrameVault",
    "Switch-1-extractor",
    "Cognitia",
    "Data-Structures-Visualizer",
    "EmuPresence-Rich-Presence-for-Discord",
    "preplab-distribuidos",
    "PDF-Toolkit---Free-PDF-Image-Tools",
    "One-Tap---Advanced-Discord-JTC-Bot",
    "assembly-pixel-renderer",
    "Task-Scheduling-Simulation",
    "ProyectoFinalDistribuidos",
]

# Exclude non-programming / markup / notebook files from the engineering stack bar
EXCLUDED_LANGS = {
    "HTML",
    "CSS",
    "SCSS",
    "Jupyter Notebook",
    "Batchfile",
    "Shell",
    "PowerShell",
    "Dockerfile",
    "Makefile",
    "CMake",
}

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg0": "#000000",
        "bg1": "#080202",
        "bg2": "#120303",
        "card_inner": "#0A0303",
        "border": "#3D0000",
        "border_soft": "#280505",
        "crimson": "#950101",
        "red": "#FF0000",
        "red_soft": "#FF3B3B",
        "glow_core": "#660000",
        "glow_mid": "#260000",
        "text": "#F4F4F6",
        "text_muted": "#A1A1AA",
        "text_dim": "#71717A",
        "watermark": "#FFFFFF",
        "watermark_opacity": "0.045",
        "scanline": "#FFFFFF",
        "scanline_opacity": "0.025",
        "grid_line": "#950101",
        "grid_opacity": "0.24",
        "tower_front_top": "#2A0606",
        "tower_front_bot": "#080202",
        "tower_side": "#170303",
        "tower_cap": "#5C0909",
        "tower_cap_hi": "#FF2A2A",
        "tower_edge": "#950101",
        "orb_core": "#FF4D4D",
        "orb_alt": "#E4E4E7",
        "orb_ring": "#71717A",
        "glyph": "#A1A1AA",
        "c0": "#140909",
        "c1": "#3D0000",
        "c2": "#7A0101",
        "c3": "#C40000",
        "c4": "#FF2424",
        "cell_stroke": "#1F0B0B",
        "bar_bg": "#1A0808",
        "lang_colors": json.dumps({
            "TypeScript": "#E4E4E7",
            "Python": "#A1A1AA",
            "Rust": "#FF0000",
            "C#": "#A30000",
            "Assembly": "#6B7280",
            "JavaScript": "#D4D4D8",
            "Java": "#7C2D2D",
            "C": "#52525B",
            "Other": "#3D0000",
        }),
    },
    "light": {
        "bg0": "#F8F8FA",
        "bg1": "#F1F1F4",
        "bg2": "#E7E7EC",
        "card_inner": "#FFFFFF",
        "border": "#D4D4D8",
        "border_soft": "#E4E4E7",
        "crimson": "#950101",
        "red": "#D90429",
        "red_soft": "#B91C1C",
        "glow_core": "#D90429",
        "glow_mid": "#F3D1D6",
        "text": "#111114",
        "text_muted": "#52525B",
        "text_dim": "#71717A",
        "watermark": "#111114",
        "watermark_opacity": "0.045",
        "scanline": "#000000",
        "scanline_opacity": "0.018",
        "grid_line": "#950101",
        "grid_opacity": "0.14",
        "tower_front_top": "#E4E4E9",
        "tower_front_bot": "#C9C9D2",
        "tower_side": "#B4B4BF",
        "tower_cap": "#F8F8FA",
        "tower_cap_hi": "#D90429",
        "tower_edge": "#9CA3AF",
        "orb_core": "#D90429",
        "orb_alt": "#3F3F46",
        "orb_ring": "#A1A1AA",
        "glyph": "#52525B",
        "c0": "#E5E5EA",
        "c1": "#F0B9C0",
        "c2": "#DC6C7A",
        "c3": "#B51225",
        "c4": "#7A0014",
        "cell_stroke": "#D8D8DF",
        "bar_bg": "#E4E4E7",
        "lang_colors": json.dumps({
            "TypeScript": "#18181B",
            "Python": "#52525B",
            "Rust": "#D90429",
            "C#": "#8F0017",
            "Assembly": "#71717A",
            "JavaScript": "#3F3F46",
            "Java": "#B45353",
            "C": "#A1A1AA",
            "Other": "#D4D4D8",
        }),
    },
}

FONT_SANS = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
FONT_MONO = "'Cascadia Code', 'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"


# ---------------------------------------------------------------------------
# GitHub API helpers (public data only)
# ---------------------------------------------------------------------------

def _get_token() -> str | None:
    return os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def _http_json(url: str, *, method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-generator",
    }
    token = _get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _gh_api(endpoint: str, *, graphql_query: str | None = None) -> Any:
    """Use GITHUB_TOKEN HTTP API when present; fall back to local `gh` CLI."""
    if _get_token():
        if graphql_query is not None:
            return _http_json(
                "https://api.github.com/graphql",
                method="POST",
                payload={"query": graphql_query},
            )
        return _http_json(f"https://api.github.com/{endpoint.lstrip('/')}")

    if graphql_query is not None:
        body = json.dumps({"query": graphql_query})
        out = subprocess.check_output(
            ["gh", "api", "graphql", "--input", "-"],
            input=body,
            text=True,
        )
        return json.loads(out)

    out = subprocess.check_output(["gh", "api", endpoint.lstrip("/")], text=True)
    return json.loads(out)


def fetch_all_public_repos() -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = _gh_api(f"users/{USERNAME}/repos?per_page=100&type=owner&page={page}")
        if not isinstance(batch, list) or not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return [r for r in repos if not r.get("private")]


def fetch_live_stats() -> dict[str, Any]:
    repos = fetch_all_public_repos()
    original = [r for r in repos if not r.get("fork") and not r.get("archived")]

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in original)
    total_forks = sum(int(r.get("forks_count", 0)) for r in original)

    repo_stars: dict[str, int] = {}
    for r in repos:
        repo_stars[r["name"]] = int(r.get("stargazers_count", 0))

    # Aggregate byte-weighted languages across public original repos
    lang_bytes: dict[str, int] = {}
    for r in original:
        name = r["name"]
        try:
            lmap = _gh_api(f"repos/{USERNAME}/{name}/languages")
            if isinstance(lmap, dict):
                for lang, b in lmap.items():
                    if lang not in EXCLUDED_LANGS:
                        lang_bytes[lang] = lang_bytes.get(lang, 0) + int(b)
        except Exception as exc:
            print(f"warn: skipping languages for {name}: {exc}", file=sys.stderr)

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: -x[1])
    top_langs: list[dict[str, Any]] = []
    other_bytes = 0
    for idx, (lang, b) in enumerate(sorted_langs):
        if idx < 5:
            top_langs.append({"name": lang, "bytes": b, "pct": round(b / total_bytes * 100, 1)})
        else:
            other_bytes += b
    if other_bytes > 0:
        top_langs.append({"name": "Other", "bytes": other_bytes, "pct": round(other_bytes / total_bytes * 100, 1)})

    # Contributions calendar via GraphQL
    query = f"""
    query {{
      user(login: "{USERNAME}") {{
        followers {{ totalCount }}
        contributionsCollection {{
          restrictedContributionsCount
          contributionCalendar {{
            totalContributions
            weeks {{
              contributionDays {{
                date
                contributionCount
                weekday
              }}
            }}
          }}
        }}
      }}
    }}
    """
    gql = _gh_api("graphql", graphql_query=query)
    if "errors" in gql:
        raise RuntimeError(f"GraphQL errors: {gql['errors']}")

    user_data = gql["data"]["user"]
    cal = user_data["contributionsCollection"]["contributionCalendar"]
    weeks_raw = cal["weeks"]
    days = [d for w in weeks_raw for d in w["contributionDays"]]

    # Public-safe total: subtract restrictedContributionsCount when running with broad scopes
    # so private commit counts are never leaked in public assets.
    restricted = int(user_data["contributionsCollection"].get("restrictedContributionsCount", 0))
    total_contribs = int(cal["totalContributions"])
    public_contribs = max(0, total_contribs - restricted)

    # Calculate streaks from the calendar
    active_days = sum(1 for d in days if int(d["contributionCount"]) > 0)
    longest_streak = 0
    run = 0
    for d in days:
        if int(d["contributionCount"]) > 0:
            run += 1
            longest_streak = max(longest_streak, run)
        else:
            run = 0

    current_streak = 0
    for i in range(len(days) - 1, -1, -1):
        cnt = int(days[i]["contributionCount"])
        if cnt > 0:
            current_streak += 1
        elif i == len(days) - 1:
            # Allow today to be 0 without breaking yesterday's streak
            continue
        else:
            break

    # Monthly buckets (last 12 calendar months) for the PS2 monolith towers
    month_buckets: dict[str, int] = {}
    for d in days:
        ym = d["date"][:7]
        month_buckets[ym] = month_buckets.get(ym, 0) + int(d["contributionCount"])
    recent_months = sorted(month_buckets.items())[-12:]

    return {
        "username": USERNAME,
        "updated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "public_original_repos": len(original),
        "public_total_repos": len(repos),
        "public_stars": total_stars,
        "public_forks": total_forks,
        "followers": int(user_data["followers"]["totalCount"]),
        "contributions_1y": public_contribs,
        "contributions_1y_incl_private": total_contribs,
        "active_days_1y": active_days,
        "longest_streak": longest_streak,
        "current_streak": current_streak,
        "max_day": max((int(d["contributionCount"]) for d in days), default=0),
        "languages": top_langs,
        "repo_stars": {k: repo_stars.get(k, 0) for k in TRACKED_REPOS},
        "monthly_activity": [{"month": m, "count": c} for m, c in recent_months],
        "weeks": [
            [{"date": d["date"], "count": int(d["contributionCount"]), "weekday": int(d["weekday"])} for d in w["contributionDays"]]
            for w in weeks_raw
        ],
    }


def load_stats(use_cache: bool = False) -> dict[str, Any]:
    if use_cache and STATS_PATH.exists():
        return json.loads(STATS_PATH.read_text(encoding="utf-8"))
    try:
        stats = fetch_live_stats()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        STATS_PATH.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
        return stats
    except Exception as exc:
        if STATS_PATH.exists():
            print(f"warn: live fetch failed ({exc}); falling back to cached stats.json", file=sys.stderr)
            return json.loads(STATS_PATH.read_text(encoding="utf-8"))
        raise


# ---------------------------------------------------------------------------
# SVG helpers
# ---------------------------------------------------------------------------

def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _corner_ticks(w: int, h: int, color: str, opacity: float = 0.65, size: int = 10, pad: int = 8) -> str:
    x0, y0 = pad, pad
    x1, y1 = w - pad, h - pad
    s = size
    return (
        f'<g fill="none" stroke="{color}" stroke-width="1.25" stroke-opacity="{opacity}" stroke-linecap="square">'
        f'<path d="M{x0},{y0+s} V{y0} H{x0+s}"/>'
        f'<path d="M{x1-s},{y0} H{x1} V{y0+s}"/>'
        f'<path d="M{x0},{y1-s} V{y1} H{x0+s}"/>'
        f'<path d="M{x1-s},{y1} H{x1} V{y1-s}"/>'
        f'</g>'
    )


def _ps_glyphs(cx: float, cy: float, color: str, accent: str, gap: float = 18.0, size: float = 3.8, opacity: float = 0.8) -> str:
    """Delicate wireframe PlayStation controller micro-glyphs: △ ○ × □."""
    xs = [cx - 1.5 * gap, cx - 0.5 * gap, cx + 0.5 * gap, cx + 1.5 * gap]
    s = size
    tri = f'<polygon points="{xs[0]:.1f},{cy-s:.1f} {xs[0]+s*1.08:.1f},{cy+s*0.85:.1f} {xs[0]-s*1.08:.1f},{cy+s*0.85:.1f}" stroke="{color}"/>'
    circ = f'<circle cx="{xs[1]:.1f}" cy="{cy:.1f}" r="{s*0.92:.1f}" stroke="{accent}"/>'
    cross = (
        f'<path d="M{xs[2]-s*0.8:.1f},{cy-s*0.8:.1f} L{xs[2]+s*0.8:.1f},{cy+s*0.8:.1f} '
        f'M{xs[2]+s*0.8:.1f},{cy-s*0.8:.1f} L{xs[2]-s*0.8:.1f},{cy+s*0.8:.1f}" stroke="{color}"/>'
    )
    sq = f'<rect x="{xs[3]-s*0.8:.1f}" y="{cy-s*0.8:.1f}" width="{s*1.6:.1f}" height="{s*1.6:.1f}" stroke="{color}"/>'
    return (
        f'<g fill="none" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}">'
        f'{tri}{circ}{cross}{sq}'
        f'</g>'
    )


def _dot_matrix(x: float, y: float, red: str, crimson: str, maroon: str, step: float = 6.0, r: float = 1.65) -> str:
    """Signature 3x3 DotMatrix motif from Soulaimane's portfolio."""
    colors = [
        [red, crimson, maroon],
        [crimson, red, crimson],
        [maroon, crimson, red],
    ]
    dots = []
    for row in range(3):
        for col in range(3):
            cx = x + col * step
            cy = y + row * step
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{colors[row][col]}"/>')
    return f'<g>{"".join(dots)}</g>'


# ---------------------------------------------------------------------------
# Hero SVG (PS2 BIOS Monolith Towers × Portfolio Crop-Box Identity)
# ---------------------------------------------------------------------------

def render_hero_svg(stats: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 880, 260
    is_dark = theme_name == "dark"

    # Build 12 PS2-inspired isometric monolith towers from real monthly activity
    monthly = stats.get("monthly_activity", [])[-12:]
    if len(monthly) < 12:
        monthly = ([{"month": "", "count": 0}] * (12 - len(monthly))) + monthly
    max_m = max((m["count"] for m in monthly), default=1) or 1

    # Arrange towers on the right stage (x = 578..838, horizon baseline y = 186)
    base_y = 184
    stage_x = 580
    spacing = 20.5
    tw = 11.5
    depth_x = 4.2
    depth_y = -3.4
    towers_svg: list[str] = []

    for i, m in enumerate(monthly):
        cnt = int(m["count"])
        ratio = (cnt / max_m) ** 0.72 if cnt > 0 else 0.0
        th = 12 + ratio * 84  # 12px..96px architectural height
        # Subtle back-row wave offset for 3D depth like the PS2 browser towers
        row_offset = (i % 3 - 1) * 5.5
        tx = stage_x + i * spacing
        ty = base_y + row_offset
        top_y = ty - th
        cap_color = t["tower_cap_hi"] if ratio > 0.62 else t["tower_cap"]
        cap_opacity = 0.92 if ratio > 0.62 else (0.55 + ratio * 0.35)
        pulse_delay = f"{i * 0.35:.2f}s"

        front_poly = (
            f'<rect x="{tx:.1f}" y="{top_y:.1f}" width="{tw:.1f}" height="{th:.1f}" '
            f'fill="url(#towerFront_{theme_name})" stroke="{t["tower_edge"]}" stroke-opacity="0.42" stroke-width="0.65"/>'
        )
        side_poly = (
            f'<polygon points="{tx+tw:.1f},{top_y:.1f} {tx+tw+depth_x:.1f},{top_y+depth_y:.1f} '
            f'{tx+tw+depth_x:.1f},{ty+depth_y:.1f} {tx+tw:.1f},{ty:.1f}" '
            f'fill="{t["tower_side"]}" stroke="{t["tower_edge"]}" stroke-opacity="0.25" stroke-width="0.5"/>'
        )
        top_poly = (
            f'<polygon points="{tx:.1f},{top_y:.1f} {tx+depth_x:.1f},{top_y+depth_y:.1f} '
            f'{tx+tw+depth_x:.1f},{top_y+depth_y:.1f} {tx+tw:.1f},{top_y:.1f}" '
            f'fill="{cap_color}" fill-opacity="{cap_opacity:.2f}"/>'
        )
        # Tiny vertical specular streak on active towers (classic PS2 translucent glass pillar feel)
        sheen = ""
        if ratio > 0.15:
            sheen = (
                f'<line x1="{tx+2.4:.1f}" y1="{top_y+2:.1f}" x2="{tx+2.4:.1f}" y2="{ty-2:.1f}" '
                f'stroke="{t["red_soft"] if ratio > 0.62 else t["text"]}" '
                f'stroke-opacity="{0.14 + ratio*0.28:.2f}" stroke-width="0.8"/>'
            )
        towers_svg.append(
            f'<g class="tower" style="animation-delay:{pulse_delay}">'
            f'{side_poly}{front_poly}{top_poly}{sheen}'
            f'</g>'
        )

    # Perspective floor grid under the monolith stage (evokes PS2 void plane)
    floor_lines: list[str] = []
    # Horizontal perspective lines
    for hy, op in [(170, 0.14), (182, 0.24), (195, 0.30), (208, 0.18)]:
        spread = (hy - 155) * 1.4
        floor_lines.append(
            f'<line x1="{570 - spread*0.3:.1f}" y1="{hy}" x2="{852:.1f}" y2="{hy}" '
            f'stroke="{t["grid_line"]}" stroke-opacity="{op * (1.0 if is_dark else 0.7):.2f}" stroke-width="0.7"/>'
        )
    # Perspective receding lines
    for k in range(7):
        bx = 560 + k * 48
        vx = 680 + (k - 2.5) * 28
        floor_lines.append(
            f'<line x1="{bx:.1f}" y1="212" x2="{vx:.1f}" y2="162" '
            f'stroke="{t["grid_line"]}" stroke-opacity="{float(t["grid_opacity"])*0.75:.2f}" stroke-width="0.65"/>'
        )

    # Orbiting PS2 "orbs of time" floating gently over the monoliths
    orbit_cx, orbit_cy = 708, 128

    updated_ym = stats.get("updated_at", "2026-12-21")
    month_label = f"12-MO ACTIVITY // {updated_ym[:7]}"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Soulaimane Ben Louaret — SPIN0ZAi GitHub Profile">
  <defs>
    <linearGradient id="bg_{theme_name}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t["bg0"]}"/>
      <stop offset="58%" stop-color="{t["bg1"]}"/>
      <stop offset="100%" stop-color="{t["bg2"]}"/>
    </linearGradient>

    <radialGradient id="horizonGlow_{theme_name}" cx="80%" cy="62%" r="44%">
      <stop offset="0%" stop-color="{t["glow_core"]}" stop-opacity="{"0.52" if is_dark else "0.22"}"/>
      <stop offset="48%" stop-color="{t["glow_mid"]}" stop-opacity="{"0.34" if is_dark else "0.14"}"/>
      <stop offset="100%" stop-color="{t["bg0"]}" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="leftGlow_{theme_name}" cx="22%" cy="38%" r="42%">
      <stop offset="0%" stop-color="{t["glow_core"]}" stop-opacity="{"0.16" if is_dark else "0.06"}"/>
      <stop offset="100%" stop-color="{t["bg0"]}" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="towerFront_{theme_name}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t["tower_front_top"]}"/>
      <stop offset="100%" stop-color="{t["tower_front_bot"]}" stop-opacity="0.92"/>
    </linearGradient>

    <pattern id="scan_{theme_name}" width="4" height="4" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="4" y2="0" stroke="{t["scanline"]}" stroke-opacity="{t["scanline_opacity"]}" stroke-width="1"/>
    </pattern>

    <clipPath id="cardClip_{theme_name}">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12"/>
    </clipPath>

    <filter id="softRedGlow_{theme_name}" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.8" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>

    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      .led {{ animation: ledPulse 2.6s ease-in-out infinite; }}
      .cursor {{ animation: blink 1.15s steps(2, start) infinite; }}
      .tower {{ animation: towerGlow 5.5s ease-in-out infinite; }}
      .orb1 {{ transform-origin: {orbit_cx}px {orbit_cy}px; animation: orbFloatA 6.2s ease-in-out infinite; }}
      .orb2 {{ transform-origin: {orbit_cx}px {orbit_cy}px; animation: orbFloatB 7.8s ease-in-out infinite; }}
      .orb3 {{ transform-origin: {orbit_cx}px {orbit_cy}px; animation: orbFloatC 5.4s ease-in-out infinite; }}
      .orb4 {{ transform-origin: {orbit_cx}px {orbit_cy}px; animation: orbFloatD 8.6s ease-in-out infinite; }}
      @keyframes ledPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes blink {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      @keyframes towerGlow {{
        0%, 100% {{ opacity: 0.90; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes orbFloatA {{
        0%, 100% {{ transform: translate(0px, 0px); opacity: 0.95; }}
        50% {{ transform: translate(10px, -9px); opacity: 0.55; }}
      }}
      @keyframes orbFloatB {{
        0%, 100% {{ transform: translate(0px, 0px); opacity: 0.65; }}
        50% {{ transform: translate(-12px, 8px); opacity: 0.95; }}
      }}
      @keyframes orbFloatC {{
        0%, 100% {{ transform: translate(0px, 0px); opacity: 0.80; }}
        50% {{ transform: translate(8px, 7px); opacity: 0.35; }}
      }}
      @keyframes orbFloatD {{
        0%, 100% {{ transform: translate(0px, 0px); opacity: 0.50; }}
        50% {{ transform: translate(-7px, -11px); opacity: 0.90; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#cardClip_{theme_name})">
    <!-- Base obsidian / satin silver canvas -->
    <rect width="{w}" height="{h}" fill="url(#bg_{theme_name})"/>
    <rect width="{w}" height="{h}" fill="url(#horizonGlow_{theme_name})"/>
    <rect width="{w}" height="{h}" fill="url(#leftGlow_{theme_name})"/>

    <!-- Subtle PS2-era giant outlined watermark (mirrors portfolio hero outline text) -->
    <text x="36" y="196" class="sans" font-size="112" font-weight="900" letter-spacing="6"
          fill="none" stroke="{t["watermark"]}" stroke-opacity="{t["watermark_opacity"]}" stroke-width="1.3">SPIN0ZAi</text>

    <!-- Ultra-subtle CRT scanlines -->
    <rect width="{w}" height="{h}" fill="url(#scan_{theme_name})"/>

    <!-- Right stage: PS2 perspective grid + 12-month monolith towers + orbiting orbs -->
    <g>{"".join(floor_lines)}</g>

    <!-- Soft tilted orbital ring around the monoliths -->
    <ellipse cx="{orbit_cx}" cy="{orbit_cy}" rx="126" ry="26" transform="rotate(-11 {orbit_cx} {orbit_cy})"
             fill="none" stroke="{t["orb_ring"]}" stroke-opacity="{"0.26" if is_dark else "0.28"}"
             stroke-width="0.8" stroke-dasharray="3 5"/>

    <!-- Vertical subtle divider separating identity & BIOS visualizer -->
    <line x1="546" y1="30" x2="546" y2="206" stroke="{t["border"]}" stroke-opacity="0.7" stroke-dasharray="2 5" stroke-width="1"/>

    <!-- Monolith towers (height = real monthly GitHub contributions) -->
    <g>{"".join(towers_svg)}</g>

    <!-- Orbiting memory-card orbs -->
    <g>
      <circle class="orb1" cx="624" cy="96" r="3.4" fill="{t["orb_core"]}" filter="url(#softRedGlow_{theme_name})"/>
      <circle class="orb2" cx="766" cy="76" r="2.4" fill="{t["orb_alt"]}"/>
      <circle class="orb3" cx="814" cy="126" r="2.8" fill="{t["orb_core"]}"/>
      <circle class="orb4" cx="688" cy="64" r="1.9" fill="{t["orb_alt"]}"/>
      <circle class="orb2" cx="604" cy="142" r="1.7" fill="{t["orb_alt"]}"/>
    </g>

    <!-- Stage micro-caption -->
    <text x="840" y="213" text-anchor="end" class="mono" font-size="8.4" letter-spacing="1.4"
          fill="{t["text_dim"]}">{_esc(month_label)}</text>
    <text x="840" y="42" text-anchor="end" class="mono" font-size="8.5" letter-spacing="1.6"
          fill="{t["text_dim"]}">EMOTION ENGINE</text>
    <line x1="744" y1="48" x2="840" y2="48" stroke="{t["red"]}" stroke-opacity="0.45" stroke-width="0.9"/>

    <!-- Left stage: Portfolio Identity -->
    <!-- Eyebrow pill -->
    <circle class="led" cx="42" cy="40" r="3.2" fill="{t["red"]}" filter="url(#softRedGlow_{theme_name})"/>
    <text x="54" y="43.5" class="mono" font-size="10.2" font-weight="600" letter-spacing="1.8"
          fill="{t["text_muted"]}">// MEMORY CARD SLOT 1  ·  SCPH-2026</text>

    <!-- Primary Name -->
    <text x="38" y="96" class="sans" font-size="33" font-weight="800" letter-spacing="0.4"
          fill="{t["text"]}">SOULAIMANE</text>
    <text x="38" y="130" class="sans" font-size="33" font-weight="800" letter-spacing="0.4"
          fill="{t["text"]}">BEN LOUARET</text>

    <!-- Hero tagline with signature portfolio Red Crop-Box -->
    <g transform="translate(38, 166)">
      <text x="0" y="0" class="sans" font-size="19" font-weight="700" fill="{t["text"]}">Building</text>

      <!-- Red Crop Box around "systems" -->
      <rect x="81" y="-21" width="90" height="29" fill="{t["red"]}" fill-opacity="{"0.08" if is_dark else "0.06"}"
            stroke="{t["red"]}" stroke-width="1.2"/>
      <!-- 4 corner anchor nodes -->
      <rect x="78.5" y="-23.5" width="4.5" height="4.5" fill="{t["red"]}"/>
      <rect x="168.5" y="-23.5" width="4.5" height="4.5" fill="{t["red"]}"/>
      <rect x="78.5" y="5.5" width="4.5" height="4.5" fill="{t["red"]}"/>
      <rect x="168.5" y="5.5" width="4.5" height="4.5" fill="{t["red"]}"/>
      <text x="126" y="-0.5" text-anchor="middle" class="sans" font-size="18.5" font-weight="800"
            fill="{t["red"]}">systems</text>

      <text x="180" y="0" class="sans" font-size="19" font-weight="700" fill="{t["text"]}">&amp; web apps</text>
      <rect class="cursor" x="292" y="-14" width="5" height="15" rx="0.8" fill="{t["red"]}" fill-opacity="0.85"/>
    </g>

    <!-- Subtitle & Stack -->
    <text x="40" y="198" class="mono" font-size="10.8" fill="{t["text_muted"]}">3rd-Year Computer Engineering · UCLM ESII Albacete</text>
    <text x="40" y="213" class="mono" font-size="9.6" letter-spacing="0.4" fill="{t["text_dim"]}">Rust  ·  C#  ·  TypeScript  ·  Python  ·  RISC-V</text>

    <!-- Bottom status strip -->
    <line x1="38" y1="226" x2="{w-38}" y2="226" stroke="{t["border"]}" stroke-dasharray="3 4" stroke-width="1"/>
    <circle cx="43" cy="242" r="2.6" fill="{t["red"]}"/>
    <text x="53" y="245.5" class="mono" font-size="9.0" font-weight="600" letter-spacing="1.2"
          fill="{t["text_muted"]}">OPEN TO 2026/27 INTERNSHIPS &amp; SYSTEMS ROLES</text>

    {_ps_glyphs(696, 242, t["glyph"], t["red"], gap=17.0, size=3.4, opacity=0.78)}

    <!-- Signature 3x3 Dot Matrix (top-left of footer right side) -->
    {_dot_matrix(824, 236, t["red"], t["crimson"], t["border"], step=5.6, r=1.55)}
  </g>

  <!-- Crisp frame border & corner registration brackets -->
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="none" stroke="{t["border"]}" stroke-width="1.2"/>
  {_corner_ticks(w, h, t["red"], opacity=0.58 if is_dark else 0.45, size=10, pad=10)}
</svg>
'''


# ---------------------------------------------------------------------------
# Divider SVG (subtle dashed line + PlayStation micro-glyphs)
# ---------------------------------------------------------------------------

def render_divider_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 880, 24
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="presentation">
  <line x1="4" y1="12" x2="394" y2="12" stroke="{t["border"]}" stroke-width="1" stroke-dasharray="4 5"/>
  {_ps_glyphs(440, 12, t["text_dim"], t["red"], gap=18.0, size=3.5, opacity=0.72)}
  <line x1="486" y1="12" x2="{w-4}" y2="12" stroke="{t["border"]}" stroke-width="1" stroke-dasharray="4 5"/>
</svg>
'''


# ---------------------------------------------------------------------------
# System Telemetry & 52-Week Activity Matrix SVG
# ---------------------------------------------------------------------------

def _cell_level(count: int, max_day: int) -> int:
    if count <= 0:
        return 0
    if count <= 2:
        return 1
    if count <= 6:
        return 2
    if count <= 14 or (max_day > 0 and count < max_day * 0.45):
        return 3
    return 4


def render_system_svg(stats: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    lang_colors: dict[str, str] = json.loads(t["lang_colors"])
    is_dark = theme_name == "dark"
    w, h = 880, 314

    # Top stat blocks
    nup_stars = int(stats.get("repo_stars", {}).get("nup-extractor", 0))
    stat_items = [
        (f"{stats['public_stars']}", "PUBLIC STARS", f"{nup_stars} on nup-extractor"),
        (f"{stats['public_original_repos']}", "ORIGINAL REPOS", "public · non-fork"),
        (f"{stats['contributions_1y']:,}", "CONTRIBUTIONS", "last 365 days"),
        (f"{stats['longest_streak']}d", "LONGEST STREAK", f"{stats['active_days_1y']} active days"),
    ]

    stats_svg: list[str] = []
    col_w = (w - 76) / 4.0
    for i, (val, label, sub) in enumerate(stat_items):
        cx = 38 + i * col_w
        if i > 0:
            stats_svg.append(
                f'<line x1="{cx:.1f}" y1="49" x2="{cx:.1f}" y2="96" stroke="{t["border"]}" stroke-dasharray="2 4" stroke-width="1"/>'
            )
        pad_x = 0 if i == 0 else 20
        val_color = t["red"] if i == 0 else t["text"]
        stats_svg.append(
            f'<text x="{cx+pad_x:.1f}" y="71" class="sans" font-size="25" font-weight="800" fill="{val_color}">{_esc(val)}</text>'
            f'<text x="{cx+pad_x:.1f}" y="86" class="mono" font-size="9.0" font-weight="700" letter-spacing="1.2" fill="{t["text_muted"]}">{_esc(label)}</text>'
            f'<text x="{cx+pad_x:.1f}" y="98" class="mono" font-size="8.6" fill="{t["text_dim"]}">{_esc(sub)}</text>'
        )

    # 52-week contribution matrix — flush aligned from x=38 to x=842 (804px)
    weeks = stats.get("weeks", [])[-52:]
    max_day = int(stats.get("max_day", 1))
    n_weeks = len(weeks) or 1
    bar_x = 38.0
    bar_w = w - 76.0  # 804px
    gap = 3.8
    cell = (bar_w - (n_weeks - 1) * gap) / n_weeks
    step = cell + gap
    grid_x = bar_x
    grid_y = 148.0  # 7 rows end at 148 + 6*step + cell ≈ 247.5
    grid_bottom = grid_y + 6 * step + cell
    level_fills = [t["c0"], t["c1"], t["c2"], t["c3"], t["c4"]]

    month_names = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_labels: list[str] = []
    last_month = None
    last_lx = -999.0
    for wi, week in enumerate(weeks):
        if not week:
            continue
        m_num = int(week[0]["date"][5:7])
        lx = grid_x + wi * step
        if m_num != last_month and (lx - last_lx) >= 36:
            month_labels.append(
                f'<text x="{lx:.1f}" y="{grid_y - 6.5:.1f}" class="mono" font-size="8.5" fill="{t["text_dim"]}">{month_names[m_num]}</text>'
            )
            last_month = m_num
            last_lx = lx

    cells_svg: list[str] = []
    for wi, week in enumerate(weeks):
        for day in week:
            row = int(day["weekday"])
            lvl = _cell_level(int(day["count"]), max_day)
            x = grid_x + wi * step
            y = grid_y + row * step
            fill = level_fills[lvl]
            stroke_attr = f' stroke="{t["cell_stroke"]}" stroke-width="0.5"' if lvl == 0 else ""
            cells_svg.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell:.2f}" height="{cell:.2f}" rx="2.2" fill="{fill}"{stroke_attr}/>'
            )

    # Stacked language distribution bar (generous 22px+ gap below matrix)
    langs = stats.get("languages", [])
    lang_label_y = grid_bottom + 20.5
    bar_y = lang_label_y + 7.5
    bar_h = 7.0
    legend_y = bar_y + 22.0
    cur_x = bar_x
    bar_segments: list[str] = []
    legend_items: list[str] = []

    total_pct = sum(float(l["pct"]) for l in langs) or 100.0
    for idx, l in enumerate(langs):
        name = str(l["name"])
        pct = float(l["pct"])
        seg_w = (pct / total_pct) * bar_w
        if idx == len(langs) - 1:
            seg_w = max(0.0, (bar_x + bar_w) - cur_x)
        col = lang_colors.get(name, lang_colors["Other"])
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y:.1f}" width="{max(seg_w, 0):.2f}" height="{bar_h:.1f}" fill="{col}"/>'
        )
        cur_x += seg_w

    # Evenly spaced horizontal legend flush across bar_x..bar_x+bar_w
    lx = bar_x
    for l in langs:
        name = str(l["name"])
        pct = float(l["pct"])
        col = lang_colors.get(name, lang_colors["Other"])
        label = f"{name} {pct:.1f}%"
        est_w = len(label) * 6.05 + 26.0
        legend_items.append(
            f'<circle cx="{lx + 3.5:.1f}" cy="{legend_y - 3.2:.1f}" r="3.2" fill="{col}"/>'
            f'<text x="{lx + 11.5:.1f}" y="{legend_y:.1f}" class="mono" font-size="9.4" fill="{t["text_muted"]}">{_esc(label)}</text>'
        )
        lx += est_w

    # Separate eyebrow row (y=124): left title, right LESS ■■■■■ MORE (zero overlap with months!)
    eyebrow_y = 125.0
    leg_end_x = bar_x + bar_w
    more_x = leg_end_x
    sq_step = 11.5
    sq_size = 8.2
    sq_start_x = more_x - 32.0 - (5 * sq_step)
    matrix_legend = [
        f'<text x="{sq_start_x - 7:.1f}" y="{eyebrow_y:.1f}" text-anchor="end" class="mono" font-size="8.0" letter-spacing="0.8" fill="{t["text_dim"]}">LESS</text>'
    ]
    for lvl in range(5):
        matrix_legend.append(
            f'<rect x="{sq_start_x + lvl*sq_step:.1f}" y="{eyebrow_y - 7.3:.1f}" width="{sq_size}" height="{sq_size}" rx="1.6" fill="{level_fills[lvl]}"/>'
        )
    matrix_legend.append(
        f'<text x="{more_x:.1f}" y="{eyebrow_y:.1f}" text-anchor="end" class="mono" font-size="8.0" letter-spacing="0.8" fill="{t["text_dim"]}">MORE</text>'
    )

    updated = stats.get("updated_at", "2026-12-21")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="SPIN0ZAi public GitHub activity, stats, and language breakdown">
  <defs>
    <linearGradient id="sysBg_{theme_name}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t["bg1"]}"/>
      <stop offset="100%" stop-color="{t["bg0"]}"/>
    </linearGradient>
    <clipPath id="barClip_{theme_name}">
      <rect x="{bar_x}" y="{bar_y:.1f}" width="{bar_w}" height="{bar_h:.1f}" rx="3.5"/>
    </clipPath>
    <clipPath id="sysClip_{theme_name}">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12"/>
    </clipPath>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>

  <g clip-path="url(#sysClip_{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#sysBg_{theme_name})"/>

    <!-- Header bar -->
    <rect x="0" y="0" width="{w}" height="34" fill="{t["card_inner"]}" fill-opacity="{"0.85" if is_dark else "0.95"}"/>
    <line x1="0" y1="34" x2="{w}" y2="34" stroke="{t["border"]}" stroke-width="1"/>
    <circle cx="22" cy="17" r="2.8" fill="{t["red"]}"/>
    <circle cx="33" cy="17" r="2.8" fill="{t["crimson"]}"/>
    <circle cx="44" cy="17" r="2.8" fill="{t["border"]}"/>
    <text x="60" y="20.5" class="mono" font-size="9.6" font-weight="600" letter-spacing="1.5" fill="{t["text_muted"]}">// SYSTEM CONFIGURATION  ·  PUBLIC TELEMETRY</text>
    <text x="{w-24}" y="20.5" text-anchor="end" class="mono" font-size="9.0" letter-spacing="1.0" fill="{t["text_dim"]}">SYNCED {_esc(updated)}  ·  SLOT 1</text>

    <!-- 4 key stats -->
    <g>{"".join(stats_svg)}</g>

    <!-- Activity matrix divider -->
    <line x1="38" y1="109" x2="{w-38}" y2="109" stroke="{t["border_soft"]}" stroke-width="1"/>

    <!-- Activity eyebrow & LESS..MORE legend (dedicated non-overlapping row) -->
    <text x="{bar_x}" y="{eyebrow_y:.1f}" class="mono" font-size="8.6" font-weight="600" letter-spacing="1.2" fill="{t["text_dim"]}">CONTRIBUTION MATRIX  ·  LAST 52 WEEKS</text>
    <g>{"".join(matrix_legend)}</g>

    <!-- Month labels -->
    <g>{"".join(month_labels)}</g>

    <!-- 52x7 memory card blocks -->
    <g>{"".join(cells_svg)}</g>

    <!-- Language bar -->
    <text x="{bar_x}" y="{lang_label_y:.1f}" class="mono" font-size="8.6" font-weight="600" letter-spacing="1.2" fill="{t["text_dim"]}">LANGUAGE MIX  ·  CODE BYTES (PUBLIC ORIGINAL REPOS)</text>
    <rect x="{bar_x}" y="{bar_y:.1f}" width="{bar_w}" height="{bar_h:.1f}" rx="3.5" fill="{t["bar_bg"]}"/>
    <g clip-path="url(#barClip_{theme_name})">{"".join(bar_segments)}</g>
    <g>{"".join(legend_items)}</g>
  </g>

  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="none" stroke="{t["border"]}" stroke-width="1.2"/>
</svg>
'''


# ---------------------------------------------------------------------------
# README auto-marker updater
# ---------------------------------------------------------------------------

def update_readme_markers(stats: dict[str, Any]) -> None:
    if not README_PATH.exists():
        return
    text = README_PATH.read_text(encoding="utf-8")
    repo_stars = stats.get("repo_stars", {})

    def replace_star(match: re.Match[str]) -> str:
        repo = match.group(1)
        count = repo_stars.get(repo)
        if count is None:
            return match.group(0)
        return f"<!-- AUTO:STAR:{repo} -->{count}★<!-- /AUTO:STAR:{repo} -->"

    text = re.sub(
        r"<!-- AUTO:STAR:([^ ]+) -->.*?<!-- /AUTO:STAR:\1 -->",
        replace_star,
        text,
    )
    text = re.sub(
        r"<!-- AUTO:UPDATED -->.*?<!-- /AUTO:UPDATED -->",
        f"<!-- AUTO:UPDATED -->{stats['updated_at']}<!-- /AUTO:UPDATED -->",
        text,
    )
    README_PATH.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    use_cache = "--offline" in sys.argv
    stats = load_stats(use_cache=use_cache)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        (ASSETS_DIR / f"hero-{theme_name}.svg").write_text(
            render_hero_svg(stats, theme_name), encoding="utf-8"
        )
        (ASSETS_DIR / f"system-{theme_name}.svg").write_text(
            render_system_svg(stats, theme_name), encoding="utf-8"
        )
        (ASSETS_DIR / f"divider-{theme_name}.svg").write_text(
            render_divider_svg(theme_name), encoding="utf-8"
        )

    update_readme_markers(stats)
    print(
        f"Generated assets for @{USERNAME} "
        f"(stars={stats['public_stars']}, repos={stats['public_original_repos']}, "
        f"contribs_1y={stats['contributions_1y']}, updated={stats['updated_at']})"
    )


if __name__ == "__main__":
    main()
