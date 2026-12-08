"""Clase base para el jugador y los enemigos: física, colisiones, vida y animación."""
import math

import pygame

from settings import GRAVITY, MAX_FALL
from sprites_factory import load_animations


def _r(v):
    return int(math.floor(v + 0.5))


class Actor:
    ANIM_FPS = {"idle": 4, "walk": 10, "jump": 6, "attack": 14, "hurt": 10}

    def __init__(self, kind, size, hp):
        self.kind = kind
        self.anims = load_animations(kind, size)
        self.rect = pygame.Rect(0, 0, *size)
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.hit_wall = False
        self.facing = 1
        self.max_hp = self.hp = hp
        self.alive = True
        self.state = "idle"
        self._anim_state, self._anim_i, self._anim_t = "idle", 0, 0.0
        self.invuln = 0.0
        self.invuln_time = 0.5
        self.hurt_t = 0.0
        self.attack_t = 0.0

    # -------------------------------------------------------------- posición
    def place(self, midbottom):
        self.rect.midbottom = (int(midbottom[0]), int(midbottom[1]))
        self.x, self.y = float(self.rect.x), float(self.rect.y)

    def place_center(self, center):
        self.rect.center = (int(center[0]), int(center[1]))
        self.x, self.y = float(self.rect.x), float(self.rect.y)

    def sync(self):
        self.x, self.y = float(self.rect.x), float(self.rect.y)

    # -------------------------------------------------------------- física
    def apply_gravity(self, dt):
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL)

    def move_and_collide(self, dt, level):
        """Mueve en X y luego en Y resolviendo colisiones con tiles, puertas y plataformas."""
        self.hit_wall = False
        self.x += self.vx * dt
        self.rect.x = _r(self.x)
        for r in level.solids_near(self.rect):
            if self.rect.colliderect(r):
                if self.vx > 0 or (self.vx == 0 and self.rect.centerx < r.centerx):
                    self.rect.right = r.left
                else:
                    self.rect.left = r.right
                self.x = float(self.rect.x)
                self.hit_wall = True
        if self.rect.left < 0:
            self.rect.left, self.hit_wall = 0, True
            self.x = 0.0
        if self.rect.right > level.map_w:
            self.rect.right, self.hit_wall = level.map_w, True
            self.x = float(self.rect.x)

        self.y += self.vy * dt
        self.rect.y = _r(self.y)
        self.on_ground = False
        for r in level.solids_near(self.rect):
            if self.rect.colliderect(r):
                if self.vy > 0 or (self.vy == 0 and self.rect.centery < r.centery):
                    self.rect.bottom = r.top
                    self.on_ground = True
                else:
                    self.rect.top = r.bottom
                self.vy = 0.0
                self.y = float(self.rect.y)
        if self.vy >= 0 and not self.on_ground:
            probe = self.rect.move(0, 1)
            if any(probe.colliderect(r) for r in level.solids_near(probe)):
                self.on_ground, self.vy = True, 0.0

    # -------------------------------------------------------------- vida
    def hurt(self, amount, src_x=None, knock=230.0):
        """Resta vida. Devuelve True si el daño se aplicó (no estaba invulnerable)."""
        if self.invuln > 0 or not self.alive:
            return False
        self.hp -= amount
        self.hurt_t = 0.3
        self.invuln = self.invuln_time
        direction = 1 if (src_x is None or self.rect.centerx >= src_x) else -1
        self.vx = direction * knock
        self.vy = -250.0
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        return True

    def tick_timers(self, dt):
        self.invuln = max(0.0, self.invuln - dt)
        self.hurt_t = max(0.0, self.hurt_t - dt)
        self.attack_t = max(0.0, self.attack_t - dt)

    # -------------------------------------------------------------- animación
    def animate(self, dt):
        if self.state != self._anim_state:
            self._anim_state, self._anim_i, self._anim_t = self.state, 0, 0.0
        frames = self.anims[self.state]
        self._anim_t += dt
        period = 1.0 / self.ANIM_FPS[self.state]
        while self._anim_t >= period:
            self._anim_t -= period
            self._anim_i = (self._anim_i + 1) % len(frames)

    def current_image(self):
        frames = self.anims[self.state]
        img = frames[self._anim_i % len(frames)]
        return pygame.transform.flip(img, True, False) if self.facing < 0 else img

    def draw(self, surf, cx, cy):
        if not self.alive:
            return
        img = self.current_image()
        surf.blit(img, img.get_rect(midbottom=(self.rect.centerx - cx, self.rect.bottom - cy)))
