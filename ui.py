"""Interfaz: menús (principal, configuración, controles, pausa, fin), HUD y tablero de estadísticas."""
import math

import pygame

from items_inventory import ITEM_DEFS, MAX_SLOTS, draw_icon
from settings import (CONTROL_LABELS, DIFFICULTIES, GOLD, GREY, JADE, LEVELS, RED, RESOLUTIONS,
                      VIEW_H, VIEW_W, WHITE)

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def text(surf, s, size, pos, color=WHITE, anchor="topleft", shadow=True):
    img = font(size).render(s, True, color)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        surf.blit(font(size).render(s, True, (0, 0, 0)), r.move(2, 2))
    surf.blit(img, r)
    return r


def wrap(s, size, max_w):
    lines, cur = [], ""
    for word in s.split():
        test = (cur + " " + word).strip()
        if font(size).size(test)[0] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_heart(surf, x, y, s, color):
    r = s // 4 + 1
    pygame.draw.circle(surf, color, (x + s // 4 + 1, y + s // 4 + 1), r)
    pygame.draw.circle(surf, color, (x + 3 * s // 4 - 1, y + s // 4 + 1), r)
    pygame.draw.polygon(surf, color, [(x, y + s // 3), (x + s, y + s // 3), (x + s // 2, y + s)])


def panel(surf, rect, alpha=170, border=GOLD):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (12, 10, 18, alpha), s.get_rect(), border_radius=12)
    surf.blit(s, rect)
    pygame.draw.rect(surf, border, rect, 2, border_radius=12)


# ------------------------------------------------------------------ HUD
class HUD:
    def draw(self, surf, gs, level, player, cfg):
        # vida y vidas
        for i in range(player.max_hp):
            draw_heart(surf, 14 + i * 24, 12, 20, RED if i < player.hp else (60, 40, 50))
        text(surf, f"Vidas x{max(0, gs.vidas)}", 24, (16, 40), GOLD)
        text(surf, f"Muertes: {gs.muertes}", 20, (16, 60))
        # estado de la misión
        llave = player.inventory.count("llave") > 0
        for i, (ok, kind) in enumerate(((level.has_stone, "piedra"), (llave, "llave"))):
            bx = pygame.Rect(16 + i * 40, 82, 34, 34)
            pygame.draw.rect(surf, (20, 18, 26), bx, border_radius=6)
            pygame.draw.rect(surf, JADE if ok else (70, 70, 80), bx, 2, border_radius=6)
            if ok:
                draw_icon(surf, kind, bx.centerx, bx.centery, 22)
        # centro: nombre del nivel
        text(surf, f"Nivel {gs.nivel_actual + 1}: {level.name}", 30, (VIEW_W // 2, 12), WHITE, "midtop")
        # derecha: datos
        text(surf, f"Puntaje {gs.puntaje}", 28, (VIEW_W - 14, 10), GOLD, "topright")
        text(surf, f"Tiempo {gs.tiempo_txt}", 24, (VIEW_W - 14, 38), WHITE, "topright")
        text(surf, f"Enemigos: {gs.enemigos_restantes}", 24, (VIEW_W - 14, 60), WHITE, "topright")
        if player.pluma_t > 0:
            text(surf, f"Pluma {player.pluma_t:0.1f}s", 22, (VIEW_W - 14, 84), JADE, "topright")
        self._inventory(surf, player, cfg)
        self._messages(surf, level, player)

    def _inventory(self, surf, player, cfg):
        inv = player.inventory
        slot, gap = 48, 6
        x0 = (VIEW_W - (MAX_SLOTS * slot + (MAX_SLOTS - 1) * gap)) // 2
        y0 = VIEW_H - slot - 12
        for i in range(MAX_SLOTS):
            r = pygame.Rect(x0 + i * (slot + gap), y0, slot, slot)
            sel = i == inv.sel and i < len(inv.slots)
            pygame.draw.rect(surf, (22, 18, 30), r, border_radius=8)
            pygame.draw.rect(surf, GOLD if sel else (90, 84, 100), r, 3 if sel else 2, border_radius=8)
            text(surf, str(i + 1), 16, (r.x + 4, r.y + 2), GREY, shadow=False)
            if i < len(inv.slots):
                kind, qty = inv.slots[i]
                draw_icon(surf, kind, r.centerx, r.centery, 26)
                if ITEM_DEFS[kind]["max"] > 1:
                    text(surf, f"x{qty}", 18, (r.right - 3, r.bottom - 2), WHITE, "bottomright")
        cur = inv.selected()
        if cur:
            d = ITEM_DEFS[cur[0]]
            hint = f"{d['nombre']} - {d['desc']}"
            keys = []
            if d["usable"]:
                keys.append(f"[{cfg.key_name('usar')}] usar")
            if d["descartable"]:
                keys.append(f"[{cfg.key_name('descartar')}] descartar")
            text(surf, hint + ("   " + "  ".join(keys) if keys else ""), 20, (VIEW_W // 2, y0 - 6), WHITE, "midbottom")

    def _messages(self, surf, level, player):
        if level.tutorial_msg:
            lines = wrap(level.tutorial_msg, 26, 620)
            h = 20 + 26 * len(lines)
            r = pygame.Rect(0, 0, 660, h)
            r.midtop = (VIEW_W // 2, 56)
            panel(surf, r, 200, JADE)
            for k, ln in enumerate(lines):
                text(surf, ln, 26, (r.centerx, r.y + 10 + k * 26), WHITE, "midtop")
        if player.toast_t > 0 and player.toast_text:
            text(surf, player.toast_text, 28, (VIEW_W // 2, VIEW_H - 112), GOLD, "midbottom")


# ------------------------------------------------------------------ tablero
def draw_stats_board(surf, gs, rect, title="Estadísticas"):
    panel(surf, rect, 215)
    text(surf, title, 38, (rect.centerx, rect.y + 14), GOLD, "midtop")
    y = rect.y + 64
    for label, value in gs.rows():
        text(surf, label, 26, (rect.x + 20, y), (200, 196, 210))
        text(surf, value, 26, (rect.right - 20, y), WHITE, "topright")
        pygame.draw.line(surf, (60, 54, 70), (rect.x + 16, y + 26), (rect.right - 16, y + 26), 1)
        y += 36


# ------------------------------------------------------------------ fondo de menús
def draw_menu_bg(surf, t):
    for y in range(0, VIEW_H, 4):
        k = y / VIEW_H
        pygame.draw.rect(surf, (int(24 + 30 * k), int(14 + 14 * k), int(34 + 20 * k)), (0, y, VIEW_W, 4))
    for i in range(14):
        x = (i * 137 + t * 12 * (1 + i % 3)) % (VIEW_W + 60) - 30
        y = (i * 71 + 40 * math.sin(t * 0.6 + i)) % VIEW_H
        s = 10 + (i % 4) * 5
        pygame.draw.polygon(surf, (70, 50, 30), [(x, y - s), (x + s, y), (x, y + s), (x - s, y)], 2)


def dim(surf, alpha=150):
    o = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
    o.fill((0, 0, 0, alpha))
    surf.blit(o, (0, 0))


# ------------------------------------------------------------------ menús
class MenuItem:
    def __init__(self, label, action=None, left=None, right=None):
        self.label, self.action, self.left, self.right = label, action, left, right

    def text(self):
        return self.label() if callable(self.label) else self.label


class ListMenu:
    def __init__(self, title, items, subtitle="", board=None, on_back=None, cx=VIEW_W // 2, y0=190, gap=52):
        self.title, self.items, self.subtitle = title, items, subtitle
        self.board, self.on_back = board, on_back
        self.cx, self.y0, self.gap = cx, y0, gap
        self.sel = 0
        self.rects = []

    def _move(self, d):
        self.sel = (self.sel + d) % len(self.items)

    def _adjust(self, item, direction):
        fn = item.left if direction < 0 else item.right
        if fn:
            fn()
            return True
        return False

    def handle_event(self, event, mouse=None):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self._move(-1)
            elif event.key == pygame.K_DOWN:
                self._move(1)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self._adjust(self.items[self.sel], -1 if event.key == pygame.K_LEFT else 1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                if self.items[self.sel].action:
                    self.items[self.sel].action()
            elif event.key == pygame.K_ESCAPE and self.on_back:
                self.on_back()
        elif event.type == pygame.MOUSEMOTION and mouse:
            for i, r in enumerate(self.rects):
                if r.collidepoint(mouse):
                    self.sel = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and mouse:
            for i, r in enumerate(self.rects):
                if r.collidepoint(mouse):
                    self.sel = i
                    it = self.items[i]
                    if (it.left or it.right) and not it.action:
                        self._adjust(it, -1 if mouse[0] < r.centerx else 1)
                    elif it.action:
                        it.action()

    def draw(self, surf, t=0.0):
        text(surf, self.title, 72 if not self.board else 56, (self.cx, 54), GOLD, "midtop")
        if self.subtitle:
            text(surf, self.subtitle, 26, (self.cx, 118 if not self.board else 104), (210, 200, 220), "midtop")
        self.rects = []
        y = self.y0
        for i, it in enumerate(self.items):
            sel = i == self.sel
            img = font(34).render(it.text(), True, GOLD if sel else WHITE)
            r = img.get_rect(center=(self.cx, y))
            box = r.inflate(70, 18)
            box.width = max(box.width, 360)
            box.centerx = self.cx
            if sel:
                pygame.draw.rect(surf, (64, 46, 30), box, border_radius=10)
                pygame.draw.rect(surf, GOLD, box, 2, border_radius=10)
            surf.blit(img, r)
            self.rects.append(box)
            y += self.gap
        if self.board:
            self.board(surf)
        text(surf, "Flechas: navegar   Enter: aceptar   Izq/Der: ajustar   Esc: volver", 20,
             (VIEW_W // 2, VIEW_H - 14), GREY, "midbottom")


class ControlsMenu(ListMenu):
    """Remapeo básico de teclas: Enter sobre una acción y pulsa la nueva tecla."""

    def __init__(self, cfg, audio, on_back):
        self.cfg, self.audio, self.waiting = cfg, audio, None
        items = [MenuItem(self._label(a), lambda a=a: self._wait(a)) for a in CONTROL_LABELS]
        items.append(MenuItem("Restablecer controles", self._reset))
        items.append(MenuItem("Volver", on_back))
        super().__init__("Controles", items, "Enter para cambiar una tecla", on_back=on_back, y0=160, gap=44)

    def _label(self, action):
        return lambda: (f"{CONTROL_LABELS[action]}: ..." if self.waiting == action
                        else f"{CONTROL_LABELS[action]}: {self.cfg.key_name(action)}")

    def _wait(self, action):
        self.waiting = action

    def _reset(self):
        from settings import DEFAULT_CONTROLS
        self.cfg.controls = dict(DEFAULT_CONTROLS)
        self.cfg.save()

    def handle_event(self, event, mouse=None):
        if self.waiting and event.type == pygame.KEYDOWN:
            if event.key != pygame.K_ESCAPE:
                for other, code in self.cfg.controls.items():       # evita teclas repetidas
                    if code == event.key and other != self.waiting:
                        self.cfg.controls[other] = self.cfg.controls[self.waiting]
                self.cfg.controls[self.waiting] = event.key
                self.cfg.save()
            self.waiting = None
            return
        if self.waiting:
            return
        super().handle_event(event, mouse)


# ------------------------------------------------------------------ constructores
def build_main_menu(game):
    return ListMenu("ECOS DEL NAHUAL", [
        MenuItem("Jugar", game.start_new_game),
        MenuItem("Configuración", lambda: game.open_settings("menu")),
        MenuItem("Salir", game.quit),
    ], "Aventura de plataformas en la mitología prehispánica", y0=250, gap=64)


def build_settings_menu(game, back):
    cfg, audio = game.cfg, game.audio

    def vol(attr, d):
        setattr(cfg, attr, round(min(1.0, max(0.0, getattr(cfg, attr) + d)), 2))
        audio.apply_volumes()
        if attr == "sfx":
            audio.play("item")
        cfg.save()

    def res(d):
        cfg.resolution = (cfg.resolution + d) % len(RESOLUTIONS)
        game.apply_resolution()
        cfg.save()

    def diff(d):
        names = list(DIFFICULTIES)
        cfg.difficulty = names[(names.index(cfg.difficulty) + d) % len(names)]
        cfg.save()

    def res_label():
        w, h = RESOLUTIONS[cfg.resolution]
        return "Resolución: Pantalla completa" if w == 0 else f"Resolución: {w}x{h}"

    return ListMenu("Configuración", [
        MenuItem(lambda: f"Música: < {int(cfg.music * 100)}% >", None, lambda: vol("music", -0.1), lambda: vol("music", 0.1)),
        MenuItem(lambda: f"Efectos: < {int(cfg.sfx * 100)}% >", None, lambda: vol("sfx", -0.1), lambda: vol("sfx", 0.1)),
        MenuItem(lambda: res_label(), None, lambda: res(-1), lambda: res(1)),
        MenuItem(lambda: f"Dificultad: < {cfg.difficulty} >", None, lambda: diff(-1), lambda: diff(1)),
        MenuItem("Controles", game.open_controls),
        MenuItem("Volver", back),
    ], "La dificultad se aplica al iniciar el siguiente nivel", on_back=back, y0=190, gap=56)


def build_pause_menu(game):
    board = lambda s: draw_stats_board(s, game.gs, pygame.Rect(500, 90, 420, 330), "Pausa - Estadísticas")
    return ListMenu("Pausa", [
        MenuItem("Continuar", game.resume),
        MenuItem("Configuración", lambda: game.open_settings("pause")),
        MenuItem("Salir al menú principal", game.to_menu),
    ], board=board, on_back=game.resume, cx=250, y0=200, gap=60)


def build_end_menu(game, victory):
    title = "¡VICTORIA!" if victory else "GAME OVER"
    sub = ("Kael purificó el altar mayor antes del eclipse" if victory
           else "Las sombras se llevaron las Piedras Elementales")
    items = [MenuItem("Jugar de nuevo" if victory else "Reintentar", game.start_new_game),
             MenuItem("Menú principal", game.to_menu)]
    board = lambda s: draw_stats_board(s, game.gs, pygame.Rect(500, 90, 420, 330),
                                       "Resumen final" if victory else "Resumen de la partida")
    return ListMenu(title, items, sub, board=board, cx=250, y0=230, gap=64)


def draw_level_intro(surf, idx, name, stone, alpha):
    o = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
    o.fill((0, 0, 0, int(210 * alpha)))
    surf.blit(o, (0, 0))
    if alpha > 0.15:
        text(surf, f"Nivel {idx + 1} de {len(LEVELS)}", 34, (VIEW_W // 2, 200), (200, 196, 210), "midtop")
        text(surf, name, 74, (VIEW_W // 2, 240), GOLD, "midtop")
        text(surf, f"Recupera la {stone}", 30, (VIEW_W // 2, 320), JADE, "midtop")
