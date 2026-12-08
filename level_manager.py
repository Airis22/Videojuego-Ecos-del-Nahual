"""Carga de niveles Tiled (.tmx) con pytmx, cámara dinámica, colisiones y mecanismos."""
import math
import os
import random

import pygame
import pytmx
from pytmx.util_pygame import load_pygame

from enemies import create_enemy
from items_inventory import Pickup, ITEM_DEFS
from settings import ASSETS_DIR, LEVELS, TILE, VIEW_H, VIEW_W


# ------------------------------------------------------------------ utilidades
def prop(obj, name, default=None):
    v = obj.properties.get(name, default) if getattr(obj, "properties", None) else default
    return default if v is None or v == "" else v


def otype(obj):
    """Tipo de un objeto de Tiled: propiedad 'tipo', o 'Class/Type', o el nombre."""
    t = prop(obj, "tipo") or getattr(obj, "type", None) or getattr(obj, "class_", None) or obj.name
    return str(t or "").lower()


def obj_rect(obj):
    return pygame.Rect(int(obj.x), int(obj.y), int(obj.width or 0), int(obj.height or 0))


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------ cámara
class Camera:
    """Cámara que sigue suavemente al jugador y respeta los bordes del mapa."""

    def __init__(self):
        self.x = self.y = 0.0

    def _target(self, rect, facing, map_w, map_h):
        tx = rect.centerx + facing * 40 - VIEW_W / 2
        ty = rect.centery - VIEW_H / 2 - 30
        tx = (map_w - VIEW_W) / 2 if map_w <= VIEW_W else max(0, min(tx, map_w - VIEW_W))
        ty = (map_h - VIEW_H) / 2 if map_h <= VIEW_H else max(0, min(ty, map_h - VIEW_H))
        return tx, ty

    def snap(self, rect, facing, map_w, map_h):
        self.x, self.y = self._target(rect, facing, map_w, map_h)

    def update(self, dt, rect, facing, map_w, map_h):
        tx, ty = self._target(rect, facing, map_w, map_h)
        k = min(1.0, dt * 5.0)
        self.x += (tx - self.x) * k
        self.y += (ty - self.y) * k


# ------------------------------------------------------------------ mecanismos
class Door:
    """Puerta de mecanismo (sólida hasta activarse) o puerta de salida (altar)."""

    def __init__(self, rect, name, kind):
        self.rect, self.name, self.kind = rect, name, kind
        self.open = False
        self.openness = 0.0

    def set_active(self, value):
        self.open = bool(value)

    @property
    def solid_rect(self):
        if self.kind != "mecanismo":
            return None
        h = int(self.rect.h * (1 - self.openness))
        if h <= 4:
            return None
        return pygame.Rect(self.rect.x, self.rect.bottom - h, self.rect.w, h)

    def update(self, dt):
        target = 1.0 if self.open else 0.0
        step = dt * 1.4
        self.openness += max(-step, min(step, target - self.openness))

    def draw(self, surf, cx, cy, ready=False):
        if self.kind == "mecanismo":
            r = self.solid_rect
            if r:
                r = r.move(-cx, -cy)
                pygame.draw.rect(surf, (104, 96, 88), r)
                pygame.draw.rect(surf, (60, 54, 50), r, 3)
                for yy in range(r.y + 12, r.bottom - 6, 24):
                    pygame.draw.line(surf, (150, 130, 80), (r.x + 6, yy), (r.right - 7, yy), 2)
        else:
            r = self.rect.move(-cx, -cy)
            col = (60, 220, 150) if ready else (200, 80, 70)
            pygame.draw.rect(surf, (45, 38, 48), r, border_radius=10)
            pygame.draw.rect(surf, col, r, 4, border_radius=10)
            inner = r.inflate(-22, -18)
            pygame.draw.rect(surf, (15, 10, 25) if not ready else (40, 90, 80), inner, border_radius=8)
            pygame.draw.circle(surf, col, (r.centerx, r.y + 14), 6)


class Switch:
    """Interruptor de piedra. modo: 'suelo' (pisar), 'presion' (mientras se pisa) o 'disparo'."""

    def __init__(self, rect, name, target, mode):
        self.rect, self.name, self.target, self.mode = rect, name, target, mode
        self.active = False

    def draw(self, surf, cx, cy):
        r = self.rect.move(-cx, -cy)
        col = (80, 230, 140) if self.active else (200, 120, 60)
        if self.mode == "disparo":
            pygame.draw.rect(surf, (96, 90, 84), r, border_radius=4)
            pygame.draw.circle(surf, col, (r.centerx, r.y + 10), 6)
            pygame.draw.circle(surf, (20, 20, 20), (r.centerx, r.y + 10), 6, 2)
            pygame.draw.line(surf, (60, 56, 52), (r.x + 4, r.y + 22), (r.right - 4, r.y + 22), 2)
        else:
            r = r.inflate(0, -4) if self.active else r
            r.bottom = self.rect.bottom - cy
            pygame.draw.rect(surf, (96, 90, 84), r, border_radius=3)
            pygame.draw.rect(surf, col, r.inflate(-10, -4), border_radius=2)


class MovingPlatform:
    """Plataforma que va y viene entre su origen y un destino cuando está activa."""

    def __init__(self, rect, name, dx, dy, speed, always):
        self.rect = rect
        self.name = name
        self.x, self.y = float(rect.x), float(rect.y)
        self.origin = (self.x, self.y)
        self.far = (self.x + dx, self.y + dy)
        self.goal = self.far
        self.speed = speed
        self.active = always
        self.wait = 0.0

    def set_active(self, value):
        if value and not self.active:
            self.wait = 1.0          # espera un instante para que el jugador pueda subir
        self.active = bool(value) or self.active

    def update(self, dt, player):
        if not self.active:
            return
        if self.wait > 0:
            self.wait -= dt
            return
        gx, gy = self.goal
        dx, dy = gx - self.x, gy - self.y
        dist = math.hypot(dx, dy)
        step = self.speed * dt
        if dist <= step:
            nx, ny = gx, gy
            self.goal = self.origin if self.goal == self.far else self.far
            self.wait = 0.8
        else:
            nx, ny = self.x + dx / dist * step, self.y + dy / dist * step
        mx, my = nx - self.x, ny - self.y
        riding = (player.alive and abs(player.rect.bottom - self.rect.top) <= 3 and
                  player.rect.right > self.rect.left and player.rect.left < self.rect.right and player.vy >= 0)
        self.x, self.y = nx, ny
        self.rect.topleft = (int(round(nx)), int(round(ny)))
        if riding:
            player.x += mx
            player.y += my
            player.rect.x, player.rect.y = int(round(player.x)), int(round(player.y))

    def draw(self, surf, cx, cy):
        r = self.rect.move(-cx, -cy)
        pygame.draw.rect(surf, (150, 130, 90), r, border_radius=4)
        pygame.draw.rect(surf, (90, 76, 50), r, 3, border_radius=4)
        for xx in range(r.x + 10, r.right - 4, 18):
            pygame.draw.line(surf, (200, 170, 90), (xx, r.y + 4), (xx, r.bottom - 5), 2)


# ------------------------------------------------------------------ nivel
class Level:
    def __init__(self, index, player, cfg, gs, audio):
        self.index, self.player, self.cfg, self.gs, self.audio = index, player, cfg, gs, audio
        meta = LEVELS[index]
        path = os.path.join(ASSETS_DIR, "maps", meta["archivo"])
        if not os.path.exists(path):
            raise FileNotFoundError(f"No existe {path}. Ejecuta: python tools/generate_levels.py")
        self.tmx = load_pygame(path)
        self.tw, self.th = self.tmx.tilewidth, self.tmx.tileheight
        self.map_w, self.map_h = self.tmx.width * self.tw, self.tmx.height * self.th
        props = self.tmx.properties or {}
        self.name = str(props.get("nombre", meta["nombre"]))
        self.stone_name = meta["piedra"]
        try:
            self.bg_color = tuple(pygame.Color(str(props.get("fondo", meta["fondo"])))[:3])
        except ValueError:
            self.bg_color = tuple(pygame.Color(meta["fondo"])[:3])

        self.solid = set()
        self.hazards = []
        self.doors, self.switches, self.platforms = [], [], []
        self.enemies, self.pickups, self.zones = [], [], []
        self.darts, self.enemy_projectiles, self.effects = [], [], []
        self.targets = {}
        self.exit_door = None
        self.spawn = (64, 64)
        self.has_stone = False
        self.completed = False
        self.tutorial_msg = None
        self.msg_cd = 0.0
        self.camera = Camera()

        self._load_tiles()
        self._load_objects()
        self.bg = self._make_background()
        gs.enemigos_restantes = len(self.enemies)
        player.enter_level(self.spawn)
        self.camera.snap(player.rect, player.facing, self.map_w, self.map_h)

    # -------------------------------------------------- carga de capas de tiles
    def _load_tiles(self):
        self.tile_surf = pygame.Surface((self.map_w, self.map_h), pygame.SRCALPHA)
        for layer in self.tmx.layers:
            if not isinstance(layer, pytmx.TiledTileLayer) or not layer.visible:
                continue
            lname = layer.name.lower()
            is_solid = lname in ("suelo", "colisiones") or str(layer.properties.get("solido", "")).lower() == "true"
            is_hazard = lname == "peligros"
            for x, y, gid in layer:
                if not gid:
                    continue
                img = self.tmx.get_tile_image_by_gid(gid)
                if img:
                    self.tile_surf.blit(img, (x * self.tw, y * self.th))
                if is_solid:
                    self.solid.add((x, y))
                if is_hazard:
                    self.hazards.append(pygame.Rect(x * self.tw + 6, y * self.th + 14, self.tw - 12, self.th - 14))

    # -------------------------------------------------- carga de capas de objetos
    def _load_objects(self):
        groups = {l.name.lower(): l for l in self.tmx.layers if isinstance(l, pytmx.TiledObjectGroup)}

        routes, loose = {}, {}
        for o in groups.get("waypoints", []):
            pts = getattr(o, "points", None)
            if pts and len(pts) > 1:
                routes[o.name] = [(float(px), float(py)) for px, py in pts]
            else:
                loose.setdefault(str(prop(o, "ruta", o.name)), []).append((int(prop(o, "orden", 0)), o.x, o.y))
        for name, pts in loose.items():
            routes[name] = [(x, y) for _, x, y in sorted(pts)]

        for o in groups.get("jugador", []):
            r = obj_rect(o)
            self.spawn = (r.centerx, r.bottom)

        for o in groups.get("enemigos", []):
            r = obj_rect(o)
            kind = otype(o)
            ruta = prop(o, "ruta")
            e = create_enemy(kind, (r.centerx, r.bottom), self.cfg.difficulty,
                             {k: v for k, v in o.properties.items()}, routes.get(ruta) if ruta else None)
            self.enemies.append(e)

        for o in groups.get("objetos", []):
            r = obj_rect(o)
            kind = otype(o)
            if kind != "piedra" and kind not in ITEM_DEFS:
                print(f"[aviso] objeto desconocido '{kind}' ignorado")
                continue
            self.pickups.append(Pickup(kind, r.center, int(prop(o, "cantidad", 1))))

        for o in groups.get("puertas", []):
            d = Door(obj_rect(o), o.name, otype(o) if otype(o) in ("salida", "mecanismo") else "mecanismo")
            self.doors.append(d)
            if d.kind == "salida":
                self.exit_door = d
            self.targets.setdefault(d.name, []).append(d)

        for o in groups.get("plataformas", []):
            always = str(prop(o, "siempre", "false")).lower() == "true"
            p = MovingPlatform(obj_rect(o), o.name, float(prop(o, "dx", 0)), float(prop(o, "dy", 0)),
                               float(prop(o, "velocidad", 60)), always)
            self.platforms.append(p)
            self.targets.setdefault(p.name, []).append(p)

        for o in groups.get("interruptores", []):
            self.switches.append(Switch(obj_rect(o), o.name, str(prop(o, "objetivo", "")),
                                        str(prop(o, "modo", "suelo")).lower()))

        for o in groups.get("tutorial", []):
            self.zones.append((obj_rect(o), str(prop(o, "mensaje", ""))))

    # -------------------------------------------------- fondo con parallax
    def _make_background(self):
        top = lerp_color(self.bg_color, (255, 255, 255), 0.18)
        bottom = lerp_color(self.bg_color, (0, 0, 0), 0.45)
        grad = pygame.Surface((VIEW_W, VIEW_H))
        for y in range(VIEW_H):
            pygame.draw.line(grad, lerp_color(top, bottom, y / VIEW_H), (0, y), (VIEW_W, y))
        if self.index == 4:                                   # eclipse
            pygame.draw.circle(grad, (255, 190, 80), (int(VIEW_W * 0.72), 120), 70, 6)
            pygame.draw.circle(grad, (8, 4, 10), (int(VIEW_W * 0.72), 120), 62)
        hills = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        rng = random.Random(self.index * 31 + 7)
        for layer, (k, amp, base, alpha) in enumerate(((2, 60, 340, 90), (3, 40, 400, 130), (5, 22, 450, 170))):
            ph = rng.random() * 6.28
            pts = [(0, VIEW_H)]
            for x in range(0, VIEW_W + 1, 8):
                pts.append((x, base + amp * math.sin(2 * math.pi * k * x / VIEW_W + ph)))
            pts.append((VIEW_W, VIEW_H))
            col = lerp_color(self.bg_color, (0, 0, 0), 0.25 + 0.2 * layer)
            pygame.draw.polygon(hills, (*col, alpha), pts)
        return grad, hills

    # -------------------------------------------------- colisiones
    def solids_near(self, rect):
        """Rects sólidos cercanos: tiles de 'Suelo', puertas cerradas y plataformas móviles."""
        out = []
        for ty in range(rect.top // self.th - 1, rect.bottom // self.th + 2):
            for tx in range(rect.left // self.tw - 1, rect.right // self.tw + 2):
                if (tx, ty) in self.solid:
                    out.append(pygame.Rect(tx * self.tw, ty * self.th, self.tw, self.th))
        for d in self.doors:
            r = d.solid_rect
            if r:
                out.append(r)
        for p in self.platforms:
            out.append(p.rect)
        return out

    def is_solid_at(self, px, py):
        if (int(px) // self.tw, int(py) // self.th) in self.solid:
            return True
        pt = (int(px), int(py))
        return any(d.solid_rect and d.solid_rect.collidepoint(pt) for d in self.doors)

    # -------------------------------------------------- lógica
    def activate(self, target, value=True):
        for obj in self.targets.get(target, []):
            obj.set_active(value)

    def spawn_effect(self, pos):
        self.effects.append([pos[0], pos[1], 0.0])

    def respawn_player(self):
        self.player.respawn(self.spawn)
        self.camera.snap(self.player.rect, 1, self.map_w, self.map_h)

    def exit_ready(self):
        return self.has_stone and self.player.inventory.count("llave") > 0

    def update(self, dt):
        p, gs, audio = self.player, self.gs, self.audio
        self.msg_cd = max(0.0, self.msg_cd - dt)

        for pl in self.platforms:
            pl.update(dt, p)
        for d in self.doors:
            d.update(dt)
        p.update(dt, self)

        # --- dardos: contra enemigos e interruptores de disparo
        for dart in self.darts:
            dart.update(dt, self)
            for e in self.enemies:
                if dart.alive and e.alive and dart.rect.colliderect(e.rect):
                    dart.alive = False
                    e.hurt(1, dart.x, 160)
            for s in self.switches:
                if dart.alive and s.mode == "disparo" and not s.active and dart.rect.colliderect(s.rect):
                    dart.alive = False
                    self._trigger(s, True)
        self.darts = [d for d in self.darts if d.alive]

        # --- enemigos y colisión enemigo -> jugador
        for e in self.enemies:
            e.update(dt, self, p)
            if e.alive and p.alive and p.rect.colliderect(e.rect):
                stomp = p.vy > 120 and p.rect.bottom - e.rect.top < 18
                if stomp:
                    e.hurt(1, p.rect.centerx, 120)
                    p.vy = -430.0
                    audio.play("salto")
                else:
                    p.hurt(e.damage, e.rect.centerx)
        for e in [e for e in self.enemies if not e.alive]:
            self._enemy_killed(e)
        self.enemies = [e for e in self.enemies if e.alive]

        for orb in self.enemy_projectiles:
            orb.update(dt, self)
            if orb.alive and p.alive and orb.rect.colliderect(p.rect):
                orb.alive = False
                p.hurt(orb.damage, orb.x)
        self.enemy_projectiles = [o for o in self.enemy_projectiles if o.alive]

        # --- peligros (púas)
        if p.alive and any(p.rect.colliderect(h) for h in self.hazards):
            p.hurt(1, p.rect.centerx + (p.facing * -1) * 10, 260)

        # --- interruptores de suelo / presión
        for s in self.switches:
            if s.mode == "disparo":
                continue
            on = p.alive and p.rect.colliderect(s.rect.inflate(0, 6))
            if s.mode == "suelo" and on and not s.active:
                self._trigger(s, True)
            elif s.mode == "presion" and on != s.active:
                self._trigger(s, on)

        # --- objetos
        for it in self.pickups:
            it.update(dt, self)
            if p.alive and p.rect.colliderect(it.rect):
                self._collect(it)
        self.pickups = [i for i in self.pickups if i.alive]

        # --- puerta de salida
        if self.exit_door and p.alive and p.rect.colliderect(self.exit_door.rect.inflate(-16, 0)):
            if self.exit_ready():
                p.inventory.consume("llave", 1)
                self.exit_door.open = True
                self.completed = True
            elif self.msg_cd <= 0:
                p.toast("Necesitas la Llave de Jade y la Piedra Elemental")
                self.msg_cd = 2.5

        # --- tutorial contextual
        self.tutorial_msg = None
        for rect, msg in self.zones:
            if msg and p.rect.colliderect(rect):
                self.tutorial_msg = self._format_msg(msg)
                break

        for fx in self.effects:
            fx[2] += dt
        self.effects = [fx for fx in self.effects if fx[2] < 0.4]

        self.camera.update(dt, p.rect, p.facing, self.map_w, self.map_h)

    def _format_msg(self, msg):
        c = self.cfg
        keys = {a: c.key_name(a) for a in c.controls}
        try:
            return msg.format(**keys)
        except (KeyError, IndexError, ValueError):
            return msg

    def _trigger(self, switch, value):
        switch.active = value
        self.activate(switch.target, value)
        self.audio.play("interruptor")
        if value:
            self.audio.play("puerta")
            self.player.toast("¡Un mecanismo se activó!")

    def _enemy_killed(self, e):
        self.gs.add_score(e.points)
        self.gs.enemigos_derrotados += 1
        self.gs.enemigos_restantes = max(0, self.gs.enemigos_restantes - 1)
        self.audio.play("enemigo_muerto")
        self.spawn_effect(e.rect.center)
        roll = random.random()
        if roll < 0.25:
            self.pickups.append(Pickup("cacao", e.rect.center, 1, falls=True))
        elif roll < 0.55:
            self.pickups.append(Pickup("dardos", e.rect.center, 4, falls=True))

    def _collect(self, it):
        p = self.player
        if it.kind == "piedra":
            self.has_stone = True
            self.gs.add_score(500)
            p.toast(f"¡{self.stone_name} recuperada!", 3.5)
            self.audio.play("item")
            it.alive = False
            return
        added = p.inventory.add(it.kind, it.qty)
        if added > 0:
            self.gs.add_score(50)
            p.toast(f"+{added} {ITEM_DEFS[it.kind]['nombre']}")
            self.audio.play("item")
            it.qty -= added
            if it.qty <= 0:
                it.alive = False
        elif self.msg_cd <= 0:
            p.toast("Inventario lleno (descarta algo con la tecla de descartar)")
            self.msg_cd = 2.0

    # -------------------------------------------------- dibujo
    def draw(self, surf):
        cx, cy = int(self.camera.x), int(self.camera.y)
        grad, hills = self.bg
        surf.blit(grad, (0, 0))
        off = int(cx * 0.25) % VIEW_W
        surf.blit(hills, (-off, 0))
        surf.blit(hills, (VIEW_W - off, 0))
        surf.blit(self.tile_surf, (-cx, -cy))
        ready = self.exit_ready()
        for d in self.doors:
            d.draw(surf, cx, cy, ready)
        for pl in self.platforms:
            pl.draw(surf, cx, cy)
        for s in self.switches:
            s.draw(surf, cx, cy)
        for it in self.pickups:
            it.draw(surf, cx, cy)
        for e in self.enemies:
            e.draw(surf, cx, cy)
        for d in self.darts:
            d.draw(surf, cx, cy)
        for o in self.enemy_projectiles:
            o.draw(surf, cx, cy)
        self.player.draw(surf, cx, cy)
        for x, y, t in self.effects:
            pygame.draw.circle(surf, (255, 230, 150), (int(x - cx), int(y - cy)), int(8 + t * 60), 2)
