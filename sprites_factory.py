"""Animaciones por estado: spritesheet si existe, dibujos animados si no.

Para usar tus propios sprites crea  assets/sprites/<tipo>.png  con 5 filas y 4 columnas:
filas = idle, walk, jump, attack, hurt (en ese orden); columnas = 4 cuadros de animación.
Tipos: kael, espectro, murcielago, guerrero, serpiente, chaman.
Sin spritesheets se generan cuatro cuadros por estado y tipo. Cada cuadro se escala
automáticamente al tamaño del hitbox de la entidad.
"""
import os

import pygame

from settings import ASSETS_DIR, STATES

FRAMES = 4
_cache = {}


def load_animations(kind, size):
    key = (kind, tuple(size))
    if key in _cache:
        return _cache[key]
    anims = None
    path = os.path.join(ASSETS_DIR, "sprites", f"{kind}.png")
    if os.path.exists(path):
        anims = _from_sheet(path, size)
    if anims is None:
        anims = {st: [_placeholder(kind, st, i, size) for i in range(FRAMES)] for st in STATES}
    _cache[key] = anims
    return anims


def _from_sheet(path, size):
    try:
        sheet = pygame.image.load(path).convert_alpha()
    except pygame.error:
        return None
    fw, fh = sheet.get_width() // FRAMES, sheet.get_height() // len(STATES)
    anims = {}
    for r, st in enumerate(STATES):
        anims[st] = [pygame.transform.smoothscale(sheet.subsurface((c * fw, r * fh, fw, fh)), size)
                     for c in range(FRAMES)]
    return anims


def _pose(state, i):
    p = {"bob": 0, "leg": 0, "arm": 0, "wing": (-5, 0, 5, 0)[i], "flash": False}
    if state == "idle":
        p["bob"] = (0, 0, 1, 1)[i]
    elif state == "walk":
        p.update(bob=(0, -1, 0, -1)[i], leg=(-4, 0, 4, 0)[i], arm=(0, 1, 0, 1)[i])
    elif state == "jump":
        p.update(bob=(-2, -3, -2, -1)[i], leg=(3, 1, -1, 1)[i], arm=(2, 1, 0, 1)[i])
    elif state == "attack":
        p.update(arm=3, bob=(0, 0, -1, 0)[i])
    elif state == "hurt":
        p.update(bob=2, arm=-2, flash=(i % 2 == 0))
    return p


def _placeholder(kind, state, i, size):
    w, h = size
    s = pygame.Surface(size, pygame.SRCALPHA)
    p = _pose(state, i)
    p["state"] = state
    DRAW[kind](s, w, h, p)
    if p["flash"]:
        s.fill((130, 70, 70, 0), special_flags=pygame.BLEND_RGB_ADD)
    return s


# ----------------------------------------------------------------- dibujos
def _kael(s, w, h, p):
    b, leg, arm, cx = p["bob"], p["leg"], p["arm"], w // 2
    pygame.draw.rect(s, (70, 40, 30), (cx - 9 + leg, h - 13, 7, 13), border_radius=2)
    pygame.draw.rect(s, (70, 40, 30), (cx + 2 - leg, h - 13, 7, 13), border_radius=2)
    pygame.draw.rect(s, (30, 150, 120), (cx - 10, h - 30 + b, 20, 19), border_radius=5)
    pygame.draw.rect(s, (230, 190, 60), (cx - 10, h - 20 + b, 20, 3))
    pygame.draw.circle(s, (200, 140, 95), (cx, h - 34 + b), 8)
    pygame.draw.rect(s, (60, 200, 150), (cx - 8, h - 40 + b, 16, 4))
    pygame.draw.rect(s, (20, 20, 20), (cx + 3, h - 36 + b, 3, 3))
    pygame.draw.line(s, (110, 80, 40), (cx, h - 24 + b), (cx + 10 + arm * 4, h - 26 + b - arm), 3)


def _espectro(s, w, h, p):
    b, clay = p["bob"], (160, 105, 72)
    pygame.draw.ellipse(s, clay, (1, 2 + b, w - 2, h - 10))
    pygame.draw.rect(s, clay, (1, h // 2 + b, w - 2, h // 2 - 4))
    for k in range(4):
        dy = p["leg"] // 2 if k % 2 else 0
        pygame.draw.circle(s, clay, (5 + k * (w - 10) // 3, h - 5 + dy), 4)
    for ex in (w // 3, 2 * w // 3):
        pygame.draw.circle(s, (20, 12, 10), (ex, h // 3 + b), 4)
        pygame.draw.circle(s, (230, 70, 50), (ex, h // 3 + b), 1)
    if p["state"] == "attack":
        pygame.draw.ellipse(s, (20, 12, 10), (w // 2 - 5, h // 2 + b, 10, 8))


def _murcielago(s, w, h, p):
    wing, cx, cy = p["wing"], w // 2, h // 2
    col = (80, 50, 110)
    pygame.draw.polygon(s, col, [(cx - 3, cy), (0, cy - 6 - wing), (3, cy + 6)])
    pygame.draw.polygon(s, col, [(cx + 3, cy), (w, cy - 6 - wing), (w - 3, cy + 6)])
    pygame.draw.ellipse(s, (50, 30, 75), (cx - 6, cy - 7, 12, 14))
    pygame.draw.polygon(s, (50, 30, 75), [(cx - 6, cy - 5), (cx - 4, cy - 10), (cx - 1, cy - 6)])
    pygame.draw.polygon(s, (50, 30, 75), [(cx + 6, cy - 5), (cx + 4, cy - 10), (cx + 1, cy - 6)])
    pygame.draw.circle(s, (240, 60, 60), (cx - 2, cy - 2), 1)
    pygame.draw.circle(s, (240, 60, 60), (cx + 2, cy - 2), 1)


def _guerrero(s, w, h, p):
    b, leg, stone = p["bob"], p["leg"], (125, 125, 135)
    pygame.draw.rect(s, (90, 90, 100), (6 + leg, h - 16, 10, 16))
    pygame.draw.rect(s, (90, 90, 100), (w - 16 - leg, h - 16, 10, 16))
    pygame.draw.rect(s, stone, (4, 14 + b, w - 8, h - 28), border_radius=4)
    pygame.draw.rect(s, (150, 150, 160), (w // 2 - 8, 2 + b, 16, 14), border_radius=3)
    pygame.draw.rect(s, (230, 160, 40), (w // 2 - 6, 7 + b, 12, 3))
    pygame.draw.rect(s, (70, 110, 90), (w - 12, 18 + b, 9, 18))
    pygame.draw.line(s, (170, 130, 70), (6, 30 + b), (6 + 6 * p["arm"], 8 + b), 3)


def _serpiente(s, w, h, p):
    n, wing = 7, p["wing"]
    for k in range(n):
        x = 6 + k * (w - 16) // (n - 1)
        y = h // 2 + int(5 * (1 if (k + wing // 5) % 2 else -1) * (0.4 + 0.1 * k))
        pygame.draw.circle(s, (40, 160, 100) if k % 2 else (30, 120, 90), (x, y), 5 - k // 4)
    hx, hy = w - 8, h // 2
    pygame.draw.circle(s, (50, 190, 120), (hx, hy), 6)
    pygame.draw.circle(s, (250, 220, 60), (hx + 2, hy - 2), 1)
    for k, c in enumerate(((230, 70, 70), (250, 190, 50), (60, 180, 240))):
        pygame.draw.line(s, c, (hx - 2, hy - 5), (hx - 8 + k * 3, hy - 11), 2)


def _chaman(s, w, h, p):
    b, cx = p["bob"], w // 2
    pygame.draw.polygon(s, (60, 30, 90), [(cx, 12 + b), (2, h), (w - 2, h)])
    pygame.draw.circle(s, (40, 20, 65), (cx, 12 + b), 9)
    pygame.draw.circle(s, (230, 60, 200), (cx + 3, 12 + b), 2)
    pygame.draw.line(s, (140, 100, 60), (w - 5, h - 2), (w - 5, 8 + b), 3)
    glow = 6 if p["state"] == "attack" else 4
    pygame.draw.circle(s, (200, 80, 240), (w - 5, 7 + b), glow)


DRAW = {"kael": _kael, "espectro": _espectro, "murcielago": _murcielago,
        "guerrero": _guerrero, "serpiente": _serpiente, "chaman": _chaman}
