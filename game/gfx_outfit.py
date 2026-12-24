"""Real pixel-level hoodie recoloring for operator.png (no colored oval halos!)."""
from __future__ import annotations

import pygame


OUTFIT_COLORS = {
    "green": (0, 245, 155),
    "cyan": (0, 210, 255),
    "amber": (255, 184, 0),
    "purple": (184, 92, 255),
}


def recolor_operator_sprite(base: pygame.Surface, outfit: str) -> pygame.Surface:
    """Recolor the operator's hoodie fabric & neon trim pixels directly (keeps skin/hair untouched)."""
    if outfit == "green" or outfit not in OUTFIT_COLORS:
        return base.copy()
    tr, tg, tb = OUTFIT_COLORS[outfit]
    out = base.copy()
    w, h = out.get_size()
    out.lock()
    for y in range(h):
        for x in range(w):
            r, g, b, a = out.get_at((x, y))
            if a == 0:
                continue
            # 1. Neon cyan/green hoodie trim stripes -> new accent color
            if (g > 110 and b > 100 and r < 95) or (g > r + 45 and g > b + 20):
                lum = max(0.35, min(1.0, (g + b) / 420.0))
                out.set_at((x, y), (int(tr * lum), int(tg * lum), int(tb * lum), a))
            # 2. Dark charcoal hoodie torso (strictly inside y=22..108, avoiding warm skin tones)
            elif 22 <= y <= 108 and not (r > g + 22 and r > 90):
                lum = (r + g + b) / 3.0
                if 20 < lum < 92:
                    mix = 0.34
                    nr = min(255, int(r * (1 - mix) + tr * mix * (lum / 90.0)))
                    ng = min(255, int(g * (1 - mix) + tg * mix * (lum / 90.0)))
                    nb = min(255, int(b * (1 - mix) + tb * mix * (lum / 90.0)))
                    out.set_at((x, y), (nr, ng, nb, a))
    out.unlock()
    return out
