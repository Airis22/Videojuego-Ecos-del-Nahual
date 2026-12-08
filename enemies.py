"""Enemigos: 5 tipos y 3 tipos de patrullaje.

  - Patrulla A <-> B ........ EspectroBarro, GuerreroPiedra
  - Patrulla por waypoints .. MurcielagoCueva, SerpienteEmplumada
  - Máquina de estados ...... ChamanOscuro (PATRULLAR -> PERSEGUIR -> ATACAR)
"""
import math

import pygame

from actor import Actor
from settings import DIFFICULTIES

_font = None


def _small_font():
    global _font
    if _font is None:
        _font = pygame.font.Font(None, 16)
    return _font


class ShadowOrb:
    """Proyectil de sombra lanzado por el Chamán Oscuro."""

    def __init__(self, pos, target, damage):
        dx, dy = target[0] - pos[0], target[1] - pos[1]
        d = math.hypot(dx, dy) or 1.0
        self.vx, self.vy = dx / d * 230, dy / d * 230
        self.x, self.y = float(pos[0]), float(pos[1])
        self.rect = pygame.Rect(0, 0, 14, 14)
        self.rect.center = (int(self.x), int(self.y))
        self.damage, self.life, self.alive = damage, 3.0, True

    def update(self, dt, level):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.center = (int(self.x), int(self.y))
        self.life -= dt
        if self.life <= 0 or any(self.rect.colliderect(r) for r in level.solids_near(self.rect)):
            self.alive = False

    def draw(self, surf, cx, cy):
        p = (self.rect.centerx - cx, self.rect.centery - cy)
        pygame.draw.circle(surf, (110, 40, 150), p, 9)
        pygame.draw.circle(surf, (210, 100, 240), p, 5)


class Enemy(Actor):
    kind = "espectro"
    size = (30, 34)
    base_hp = 2
    base_dmg = 1
    speed = 55.0
    points = 100
    flies = False
    nombre = "Enemigo"

    def __init__(self, midbottom, difficulty, props=None, waypoints=None):
        d = DIFFICULTIES[difficulty]
        super().__init__(self.kind, self.size, max(1, round(self.base_hp * d["enemy_hp"])))
        self.damage = max(1, round(self.base_dmg * d["enemy_dmg"]))
        self.invuln_time = 0.15
        self.props = props or {}
        self.place(midbottom)
        self.dir = 1
        self.wait = 0.0
        self.setup(waypoints)

    def setup(self, waypoints):
        pass

    def think(self, dt, level, player):
        pass

    # ------------------------------------------------ patrullaje A <-> B
    def setup_ab(self):
        left = float(self.props.get("limite_izq", 96))
        right = float(self.props.get("limite_der", 96))
        self.x_min, self.x_max = self.rect.centerx - left, self.rect.centerx + right

    def patrol_ab(self, dt, level):
        if self.wait > 0:
            self.wait -= dt
            self.vx = 0.0
            return
        ahead_x = self.rect.centerx + self.dir * (self.rect.w // 2 + 3)
        edge = self.on_ground and not level.is_solid_at(ahead_x, self.rect.bottom + 4)
        wall = level.is_solid_at(ahead_x, self.rect.centery)
        at_limit = (self.dir > 0 and self.rect.centerx >= self.x_max) or \
                   (self.dir < 0 and self.rect.centerx <= self.x_min)
        if at_limit or edge or wall:
            self.dir *= -1
            self.wait = 0.5
            self.vx = 0.0
            return
        self.vx = self.dir * self.speed
        self.facing = self.dir

    # ------------------------------------------------ patrullaje por waypoints
    def setup_wp(self, waypoints):
        if not waypoints:
            cx, cy = self.rect.center
            waypoints = [(cx - 96, cy), (cx + 96, cy)]
        self.wps = [(float(x), float(y)) for x, y in waypoints]
        self.wi = 1 % len(self.wps)
        self.place_center(self.wps[0])

    def patrol_wp(self, dt):
        tx, ty = self.wps[self.wi]
        dx, dy = tx - self.rect.centerx, ty - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist <= self.speed * dt + 1:
            self.wi = (self.wi + 1) % len(self.wps)
            self.vx = self.vy = 0.0
            return
        self.vx, self.vy = dx / dist * self.speed, dy / dist * self.speed
        if abs(dx) > 2:
            self.facing = 1 if dx > 0 else -1

    # ------------------------------------------------ ciclo de vida
    def update(self, dt, level, player):
        if not self.alive:
            return
        self.tick_timers(dt)
        if self.hurt_t <= 0:
            self.think(dt, level, player)
            near = abs(player.rect.centerx - self.rect.centerx) < 46 and abs(player.rect.centery - self.rect.centery) < 40
            if near and self.attack_t <= 0 and player.alive:
                self.attack_t = 0.3            # animación de ataque cuerpo a cuerpo
        else:
            self.vx *= 0.9
        if self.flies:
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.rect.x, self.rect.y = int(round(self.x)), int(round(self.y))
        else:
            self.apply_gravity(dt)
            self.move_and_collide(dt, level)
        self._pick_state()
        self.animate(dt)

    def _pick_state(self):
        if self.hurt_t > 0:
            self.state = "hurt"
        elif self.attack_t > 0:
            self.state = "attack"
        elif (not self.flies and not self.on_ground) or (self.flies and self.vy < -30):
            self.state = "jump"
        elif abs(self.vx) > 5 or (self.flies and abs(self.vy) > 5):
            self.state = "walk"
        else:
            self.state = "idle"

    def draw(self, surf, cx, cy):
        super().draw(surf, cx, cy)
        if self.alive and self.hp < self.max_hp:
            w = self.rect.w
            bar = pygame.Rect(self.rect.x - cx, self.rect.y - cy - 8, w, 4)
            pygame.draw.rect(surf, (60, 20, 20), bar)
            pygame.draw.rect(surf, (220, 60, 60), (bar.x, bar.y, int(w * self.hp / self.max_hp), 4))


class EspectroBarro(Enemy):
    kind, size, base_hp, speed, points = "espectro", (30, 34), 2, 55.0, 100
    nombre = "Espectro de Barro"

    def setup(self, waypoints):
        self.setup_ab()

    def think(self, dt, level, player):
        self.patrol_ab(dt, level)


class GuerreroPiedra(Enemy):
    kind, size, base_hp, base_dmg, speed, points = "guerrero", (36, 48), 5, 2, 42.0, 250
    nombre = "Guerrero de Piedra"

    def setup(self, waypoints):
        self.setup_ab()

    def think(self, dt, level, player):
        self.patrol_ab(dt, level)


class MurcielagoCueva(Enemy):
    kind, size, base_hp, speed, points, flies = "murcielago", (30, 22), 1, 95.0, 120, True
    nombre = "Murciélago de Cueva"

    def setup(self, waypoints):
        self.setup_wp(waypoints)

    def think(self, dt, level, player):
        self.patrol_wp(dt)


class SerpienteEmplumada(Enemy):
    kind, size, base_hp, speed, points, flies = "serpiente", (46, 24), 3, 85.0, 200, True
    nombre = "Serpiente Emplumada"

    def setup(self, waypoints):
        self.setup_wp(waypoints)

    def think(self, dt, level, player):
        self.patrol_wp(dt)


class ChamanOscuro(Enemy):
    """Máquina de estados finitos: PATRULLAR -> PERSEGUIR -> ATACAR."""
    kind, size, base_hp, speed, points = "chaman", (30, 42), 3, 60.0, 300
    nombre = "Chamán Oscuro"
    PATRULLAR, PERSEGUIR, ATACAR = "PATRULLAR", "PERSEGUIR", "ATACAR"
    DETECT_RANGE = 230
    ATTACK_RANGE = 150

    def setup(self, waypoints):
        self.setup_ab()
        self.fsm = self.PATRULLAR
        self.cooldown = 1.0

    def think(self, dt, level, player):
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        seen = player.alive and abs(dy) < 110
        side = 1 if dx >= 0 else -1

        if self.fsm == self.PATRULLAR:
            self.patrol_ab(dt, level)
            if seen and dist <= self.DETECT_RANGE:
                self.fsm = self.PERSEGUIR

        elif self.fsm == self.PERSEGUIR:
            self.facing = side
            ahead_x = self.rect.centerx + side * (self.rect.w // 2 + 3)
            edge = self.on_ground and not level.is_solid_at(ahead_x, self.rect.bottom + 4)
            self.vx = 0.0 if edge else side * self.speed * 1.7
            if self.on_ground and self.hit_wall:
                self.vy = -540.0                      # salta obstáculos
            if seen and dist <= self.ATTACK_RANGE:
                self.fsm, self.cooldown = self.ATACAR, 0.5
            elif not seen or dist > self.DETECT_RANGE * 1.4:
                self.fsm = self.PATRULLAR
                self.x_min, self.x_max = self.rect.centerx - 96, self.rect.centerx + 96

        elif self.fsm == self.ATACAR:
            self.vx = 0.0
            self.facing = side
            self.cooldown -= dt
            if self.cooldown <= 0:
                origin = (self.rect.centerx + side * 14, self.rect.top + 8)
                level.enemy_projectiles.append(ShadowOrb(origin, player.rect.center, self.damage))
                self.attack_t, self.cooldown = 0.4, 1.6
            if not seen or dist > self.ATTACK_RANGE * 1.25:
                self.fsm = self.PERSEGUIR

    def draw(self, surf, cx, cy):
        super().draw(surf, cx, cy)
        if self.alive:
            label = _small_font().render(self.fsm, True, (230, 190, 255))
            surf.blit(label, label.get_rect(midbottom=(self.rect.centerx - cx, self.rect.y - cy - 10)))


ENEMY_CLASSES = {
    "espectro": EspectroBarro,
    "murcielago": MurcielagoCueva,
    "guerrero": GuerreroPiedra,
    "serpiente": SerpienteEmplumada,
    "chaman": ChamanOscuro,
}


def create_enemy(kind, midbottom, difficulty, props=None, waypoints=None):
    cls = ENEMY_CLASSES.get(kind)
    if cls is None:
        raise ValueError(f"Tipo de enemigo desconocido: '{kind}' (usa: {', '.join(ENEMY_CLASSES)})")
    return cls(midbottom, difficulty, props, waypoints)
