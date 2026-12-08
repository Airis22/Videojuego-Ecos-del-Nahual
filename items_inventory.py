"""Objetos recolectables, inventario visual (lógica) e íconos."""
import math

import pygame

from settings import GRAVITY

MAX_SLOTS = 6

ITEM_DEFS = {
    "cacao": {"nombre": "Semilla de Cacao", "max": 5, "usable": True, "descartable": True,
              "desc": "Restaura 2 de vida"},
    "dardos": {"nombre": "Dardos de Obsidiana", "max": 30, "usable": False, "descartable": True,
               "desc": "Munición de la cerbatana"},
    "llave": {"nombre": "Llave de Jade", "max": 1, "usable": False, "descartable": False,
              "desc": "Abre la salida del nivel"},
    "pluma": {"nombre": "Pluma de Quetzal", "max": 3, "usable": True, "descartable": True,
              "desc": "10 s de doble salto y más velocidad"},
}


def draw_icon(surf, kind, cx, cy, size=22):
    """Dibuja el ícono de un objeto centrado en (cx, cy)."""
    s = size // 2
    if kind == "cacao":
        pygame.draw.ellipse(surf, (120, 70, 40), (cx - s * 0.7, cy - s, s * 1.4, s * 2))
        pygame.draw.line(surf, (70, 40, 25), (cx, cy - s), (cx, cy + s), 2)
        pygame.draw.circle(surf, (200, 150, 100), (cx - 3, cy - 3), 2)
    elif kind == "dardos":
        for dx in (-5, 0, 5):
            pygame.draw.line(surf, (50, 50, 70), (cx + dx - 3, cy + s), (cx + dx + 3, cy - s + 3), 2)
            pygame.draw.polygon(surf, (30, 30, 40), [(cx + dx + 1, cy - s - 1), (cx + dx + 6, cy - s + 5),
                                                      (cx + dx + 2, cy - s + 6)])
    elif kind == "llave":
        pygame.draw.circle(surf, (60, 200, 140), (cx - 4, cy - 4), s * 0.55, 3)
        pygame.draw.line(surf, (60, 200, 140), (cx - 1, cy - 1), (cx + s * 0.8, cy + s * 0.8), 3)
        pygame.draw.line(surf, (60, 200, 140), (cx + s * 0.4, cy + s * 0.4), (cx + s * 0.4 + 3, cy + s * 0.4 - 3), 3)
    elif kind == "pluma":
        pygame.draw.polygon(surf, (40, 200, 110), [(cx - s, cy + s), (cx - s * 0.2, cy - s), (cx + s * 0.8, cy - s * 0.3),
                                                   (cx + s * 0.3, cy + s * 0.4)])
        pygame.draw.line(surf, (240, 220, 90), (cx - s, cy + s), (cx + s * 0.5, cy - s * 0.5), 2)
    elif kind == "piedra":
        pts = [(cx, cy - s), (cx + s * 0.8, cy), (cx, cy + s), (cx - s * 0.8, cy)]
        pygame.draw.polygon(surf, (240, 190, 70), pts)
        pygame.draw.polygon(surf, (255, 240, 170), pts, 2)


class Pickup:
    """Objeto en el mapa. 'piedra' es la Piedra Elemental del nivel (no va al inventario)."""

    def __init__(self, kind, center, qty=1, falls=False):
        size = 26 if kind == "piedra" else 20
        self.kind, self.qty, self.falls = kind, qty, falls
        self.rect = pygame.Rect(0, 0, size, size)
        self.rect.center = (int(center[0]), int(center[1]))
        self.y = float(self.rect.y)
        self.vy = 0.0
        self.t = (center[0] % 7) * 0.4
        self.alive = True

    def update(self, dt, level):
        self.t += dt
        if self.falls:
            self.vy += GRAVITY * 0.6 * dt
            self.y += self.vy * dt
            self.rect.y = int(self.y)
            for r in level.solids_near(self.rect):
                if self.rect.colliderect(r):
                    self.rect.bottom = r.top
                    self.y, self.vy, self.falls = float(self.rect.y), 0.0, False

    def draw(self, surf, cx, cy):
        bob = 0 if self.falls else int(math.sin(self.t * 3) * 3)
        x, y = self.rect.centerx - cx, self.rect.centery - cy + bob
        if self.kind == "piedra":
            pygame.draw.circle(surf, (110, 90, 40), (x, y), 20 + int(math.sin(self.t * 4) * 2), 2)
            draw_icon(surf, "piedra", x, y, 28)
        else:
            draw_icon(surf, self.kind, x, y, 22)


class Inventory:
    def __init__(self):
        self.slots = []        # lista de [tipo, cantidad]
        self.sel = 0

    def add(self, kind, qty=1):
        """Agrega objetos apilando. Devuelve cuántos se pudieron guardar."""
        limit, left = ITEM_DEFS[kind]["max"], qty
        for slot in self.slots:
            if slot[0] == kind and slot[1] < limit:
                take = min(limit - slot[1], left)
                slot[1] += take
                left -= take
        while left > 0 and len(self.slots) < MAX_SLOTS:
            take = min(limit, left)
            self.slots.append([kind, take])
            left -= take
        return qty - left

    def count(self, kind):
        return sum(q for k, q in self.slots if k == kind)

    def consume(self, kind, n=1):
        if self.count(kind) < n:
            return False
        for slot in list(self.slots):
            if slot[0] == kind and n > 0:
                take = min(slot[1], n)
                slot[1] -= take
                n -= take
                if slot[1] == 0:
                    self.slots.remove(slot)
        self.sel = min(self.sel, max(0, len(self.slots) - 1))
        return True

    def select(self, i):
        if self.slots:
            self.sel = max(0, min(i, len(self.slots) - 1))

    def cycle(self, d):
        if self.slots:
            self.sel = (self.sel + d) % len(self.slots)

    def selected(self):
        return self.slots[self.sel] if self.slots else None

    def use_selected(self, player):
        """Usa el objeto seleccionado. Devuelve (mensaje, sonido)."""
        slot = self.selected()
        if not slot:
            return "Inventario vacío", None
        kind = slot[0]
        if kind == "cacao":
            if player.hp >= player.max_hp:
                return "Ya tienes la vida completa", None
            player.hp = min(player.max_hp, player.hp + 2)
            self.consume("cacao", 1)
            return "Semilla de Cacao: +2 de vida", "item"
        if kind == "pluma":
            player.pluma_t = 10.0
            self.consume("pluma", 1)
            return "¡Pluma de Quetzal! Doble salto y velocidad", "item"
        return f"{ITEM_DEFS[kind]['nombre']} no se puede usar así", None

    def discard_selected(self):
        slot = self.selected()
        if not slot:
            return "Inventario vacío"
        if not ITEM_DEFS[slot[0]]["descartable"]:
            return "No puedes descartar este objeto"
        name = ITEM_DEFS[slot[0]]["nombre"]
        self.slots.remove(slot)
        self.sel = min(self.sel, max(0, len(self.slots) - 1))
        return f"Descartaste: {name}"
