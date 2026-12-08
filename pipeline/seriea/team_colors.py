"""
Serie A — primary/secondary colours for the clubs, for the PNG renderer and the Match Centre's colour clash guard.
``get_team_colors`` matches by exact name, then case-insensitively, then accent-folded, then a neutral grey.
"""

import unicodedata

SERIEA_TEAM_COLORS: dict[str, dict[str, str]] = {
    "Atalanta":    {"primary": "#1E71B8", "secondary": "#000000"},
    "Bologna":     {"primary": "#A21C26", "secondary": "#1A2F48"},
    "Cagliari":    {"primary": "#A6192E", "secondary": "#002350"},
    "Como":        {"primary": "#1B3D8F", "secondary": "#FFFFFF"},
    "Fiorentina":  {"primary": "#592C82", "secondary": "#FFFFFF"},
    "Frosinone":   {"primary": "#FFD200", "secondary": "#00529F"},
    "Genoa":       {"primary": "#A6192E", "secondary": "#002D62"},
    "Inter":       {"primary": "#0068A8", "secondary": "#000000"},
    "Juventus":    {"primary": "#000000", "secondary": "#FFFFFF"},
    "Lazio":       {"primary": "#87D8F7", "secondary": "#FFFFFF"},
    "Lecce":       {"primary": "#FFD200", "secondary": "#D4001C"},
    "Milan":       {"primary": "#FB090B", "secondary": "#000000"},
    "Monza":       {"primary": "#E4002B", "secondary": "#FFFFFF"},
    "Napoli":      {"primary": "#12A0D7", "secondary": "#FFFFFF"},
    "Parma":       {"primary": "#FFD200", "secondary": "#1B3D8F"},
    "Roma":        {"primary": "#8E1F2F", "secondary": "#F0BC42"},
    "Sassuolo":    {"primary": "#00A752", "secondary": "#000000"},
    "Torino":      {"primary": "#8A1E03", "secondary": "#FFFFFF"},
    "Udinese":     {"primary": "#7A7A7A", "secondary": "#000000"},
    "Venezia":     {"primary": "#F26522", "secondary": "#00563F"},
    # clubs from other recent seasons and common alias spellings
    "Empoli":      {"primary": "#00579C", "secondary": "#FFFFFF"},
    "Hellas Verona": {"primary": "#FFD200", "secondary": "#003C82"},
    "Verona":      {"primary": "#FFD200", "secondary": "#003C82"},
    "Pisa":        {"primary": "#00205B", "secondary": "#000000"},
    "Cremonese":   {"primary": "#A6192E", "secondary": "#8A8D8F"},
    "Salernitana": {"primary": "#8B1A1A", "secondary": "#FFFFFF"},
    "Internazionale": {"primary": "#0068A8", "secondary": "#000000"},
    "AC Milan":    {"primary": "#FB090B", "secondary": "#000000"},
    "AS Roma":     {"primary": "#8E1F2F", "secondary": "#F0BC42"},
}

# Drop-in alias so the ported renderer.py (which imports WC2026_TEAM_COLORS) works unchanged.
WC2026_TEAM_COLORS = SERIEA_TEAM_COLORS


def _fold(name: str) -> str:
    """Case- and accent-insensitive lookup key: e.g. 'Nott'm Forest' variants fold together."""
    stripped = unicodedata.normalize("NFKD", (name or "").strip())
    return "".join(c for c in stripped if not unicodedata.combining(c)).casefold()


def get_team_colors(team_name: str, fallback_home: bool = True) -> dict[str, str]:
    """Return {'primary': hex, 'secondary': hex} for a team."""
    name_clean = (team_name or "").strip()
    if name_clean in SERIEA_TEAM_COLORS:
        return SERIEA_TEAM_COLORS[name_clean]
    lower = name_clean.lower()
    for k, v in SERIEA_TEAM_COLORS.items():
        if k.lower() == lower:
            return v
    # Accent-fold before giving up: a feed occasionally sends a diacritic variant of an
    # otherwise-known name, and a miss here silently renders the club grey in the PNGs.
    folded = _fold(name_clean)
    for k, v in SERIEA_TEAM_COLORS.items():
        if _fold(k) == folded:
            return v
    return {"primary": "#6b7a99" if fallback_home else "#4a5870", "secondary": "#FFFFFF"}
