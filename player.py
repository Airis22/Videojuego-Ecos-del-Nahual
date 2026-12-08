"""Kael, el joven guardián: movimiento, salto, cerbatana, vida e inventario."""
import pygame

from actor import Actor
from items_inventory import Inventory
from settings import DIFFICULTIES, GRAVITY

WALK_SPEED = 210.0
JUMP_V = 640.0
SHOOT_COOLDOWN = 0.35
JUMP_KEYS = (pygame.K_w, pygame.K_UP)
LEFT_KEYS = (pygame.K_a,)
RIGHT_KEYS = (pygame.K_d,)
NUM_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6)


class Dart:
    """Dardo de obsidiana disparado con la cerbatana."""

    def __init__(self, x, y, direction):
        self.rect = pygame.Rect(0, 0, 14, 5)
        self.rect.center = (int(x), int(y))
        self.x, self.y = float(x), float(y)
        self.vx = 540.0 * direction
        self.life = 1.3
        self.alive = True

    def update(self, dt, level):
        self.x += self.vx * dt
        self.rect.center = (int(self.x), int(self.y))
        self.life -= dt
        if self.life <= 0 or any(self.rect.colliderect(r) for r in level.solids_near(self.rect)):
            self.alive = False

    def draw(self, surf, cx, cy):
        r = self.rect.move(-cx, -cy)
        pygame.draw.rect(surf, (35, 35, 50), r)
        tip = r.right if self.vx > 0 else r.left
        pygame.draw.circle(surf, (190, 190, 210), (tip, r.centery), 3)


class Kael(Actor):
    def __init__(self, audio, cfg):
        super().__init__("kael", (26, 42), 5)
        self.audio, self.cfg = audio, cfg
        self.invuln_time = 1.2
        self.inventory = Inventory()
        self.inventory.add("dardos", 12)
        self.pluma_t = 0.0
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.air_jumps = 0
        self.shoot_cd = 0.0
        self.shoot_req = False
        self.toast_text, self.toast_t = "", 0.0
        self.configure(cfg.difficulty)

    # -------------------------------------------------------------- utilidades
    def configure(self, difficulty):
        self.max_hp = DIFFICULTIES[difficulty]["player_hp"]
        self.hp = min(self.hp, self.max_hp) if self.alive else self.max_hp

    def toast(self, text, dur=2.5):
        self.toast_text, self.toast_t = text, dur

    def enter_level(self, spawn):
        """Coloca a Kael al inicio de un nivel recuperando toda su vida."""
        self.configure(self.cfg.difficulty)
        self.max_hp = DIFFICULTIES[self.cfg.difficulty]["player_hp"]
        self.respawn(spawn)

    def respawn(self, spawn):
        self.hp, self.alive = self.max_hp, True
        self.place(spawn)
        self.vx = self.vy = 0.0
        self.invuln, self.hurt_t, self.attack_t = 2.0, 0.0, 0.0
        self.pluma_t = 0.0

    # -------------------------------------------------------------- entrada
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        c = self.cfg
        if event.key == c.key("saltar") or event.key in JUMP_KEYS:
            self.jump_buffer = 0.12
        elif event.key == c.key("disparar"):
            self.shoot_req = True
        elif event.key == c.key("usar"):
            msg, snd = self.inventory.use_selected(self)
            self.toast(msg)
            if snd:
                self.audio.play(snd)
        elif event.key == c.key("descartar"):
            self.toast(self.inventory.discard_selected())
        elif event.key == c.key("anterior"):
            self.inventory.cycle(-1)
        elif event.key == c.key("siguiente"):
            self.inventory.cycle(1)
        elif event.key in NUM_KEYS:
            self.inventory.select(NUM_KEYS.index(event.key))

    # -------------------------------------------------------------- lógica
    def update(self, dt, level):
        keys = pygame.key.get_pressed()
        c = self.cfg
        self.tick_timers(dt)
        self.shoot_cd = max(0.0, self.shoot_cd - dt)
        self.pluma_t = max(0.0, self.pluma_t - dt)
        self.toast_t = max(0.0, self.toast_t - dt)
        self.jump_buffer = max(0.0, self.jump_buffer - dt)

        left = keys[c.key("izquierda")] or any(keys[k] for k in LEFT_KEYS)
        right = keys[c.key("derecha")] or any(keys[k] for k in RIGHT_KEYS)
        holding_jump = keys[c.key("saltar")] or any(keys[k] for k in JUMP_KEYS)
        speed = WALK_SPEED * (1.35 if self.pluma_t > 0 else 1.0)

        if self.hurt_t > 0:                      # empujón: sin control
            self.vx *= 0.92
        else:
            move = int(right) - int(left)
            self.vx = move * speed
            if move:
                self.facing = move

        # salto con "coyote time", buffer y doble salto (pluma)
        self.coyote = 0.1 if self.on_ground else max(0.0, self.coyote - dt)
        if self.on_ground:
            self.air_jumps = 1 if self.pluma_t > 0 else 0
        if self.jump_buffer > 0 and self.hurt_t <= 0:
            if self.coyote > 0:
                self._jump()
            elif self.air_jumps > 0 and self.pluma_t > 0:
                self.air_jumps -= 1
                self._jump()
        if self.vy < -250 and not holding_jump:   # salto corto si sueltas la tecla
            self.vy += GRAVITY * dt * 1.2

        if self.shoot_req:
            self._shoot(level)
        self.shoot_req = False

        self.apply_gravity(dt)
        self.move_and_collide(dt, level)

        if self.rect.top > level.map_h + 160:      # cayó al vacío
            self.hp, self.alive = 0, False

        if self.hurt_t > 0:
            self.state = "hurt"
        elif self.attack_t > 0:
            self.state = "attack"
        elif not self.on_ground:
            self.state = "jump"
        elif abs(self.vx) > 10:
            self.state = "walk"
        else:
            self.state = "idle"
        self.animate(dt)

    def _jump(self):
        self.vy = -JUMP_V
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.on_ground = False
        self.audio.play("salto")

    def _shoot(self, level):
        if self.shoot_cd > 0:
            return
        if self.inventory.consume("dardos", 1):
            level.darts.append(Dart(self.rect.centerx + self.facing * 16, self.rect.centery - 6, self.facing))
            self.attack_t, self.shoot_cd = 0.25, SHOOT_COOLDOWN
            self.audio.play("disparo")
        else:
            self.shoot_cd = 0.4
            self.toast("¡Sin dardos!")
            self.audio.play("sin_municion")

    def hurt(self, amount, src_x=None, knock=230.0):
        applied = super().hurt(amount, src_x, knock)
        if applied and self.alive:
            self.audio.play("dano")
        return applied

    # -------------------------------------------------------------- dibujo
    def draw(self, surf, cx, cy):
        if not self.alive:
            return
        if self.invuln > 0 and int(self.invuln * 18) % 2 == 0:
            return
        if self.pluma_t > 0:
            pygame.draw.circle(surf, (40, 200, 110), (self.rect.centerx - cx, self.rect.centery - cy), 30, 2)
        super().draw(surf, cx, cy)
