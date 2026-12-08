"""Ecos del Nahual - bucle principal y control de escenas."""
import sys

import pygame

from settings import CFG, FPS, LEVELS, RESOLUTIONS, TITLE, VIEW_H, VIEW_W

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

from audio import AudioManager          # noqa: E402  (después de pygame.init)
from game_state import GameState        # noqa: E402
from level_manager import Level         # noqa: E402
from player import Kael                 # noqa: E402
import ui                               # noqa: E402

INTRO_TIME = 2.6


class Game:
    def __init__(self):
        self.cfg = CFG
        self.gs = GameState()
        self.clock = pygame.time.Clock()
        self.canvas = pygame.Surface((VIEW_W, VIEW_H))
        self.freeze = None
        self.window = None
        self.scale, self.offset = 1.0, (0, 0)
        self.apply_resolution()
        pygame.display.set_caption(TITLE)
        self.audio = AudioManager(self.cfg)
        self.hud = ui.HUD()
        self.player = None
        self.level = None
        self.menu = ui.build_main_menu(self)
        self.state = "menu"
        self.settings_from = "menu"
        self.intro_t = 0.0
        self.time = 0.0
        self.running = True

    # ------------------------------------------------------------ ventana
    def apply_resolution(self):
        w, h = RESOLUTIONS[self.cfg.resolution]
        if w == 0:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode((w, h))

    def _present(self):
        ww, wh = self.window.get_size()
        self.scale = min(ww / VIEW_W, wh / VIEW_H)
        sw, sh = int(VIEW_W * self.scale), int(VIEW_H * self.scale)
        self.offset = ((ww - sw) // 2, (wh - sh) // 2)
        self.window.fill((0, 0, 0))
        if (sw, sh) == (VIEW_W, VIEW_H):
            self.window.blit(self.canvas, self.offset)
        else:
            self.window.blit(pygame.transform.scale(self.canvas, (sw, sh)), self.offset)
        pygame.display.flip()

    def to_logical(self, pos):
        return ((pos[0] - self.offset[0]) / self.scale, (pos[1] - self.offset[1]) / self.scale)

    # ------------------------------------------------------------ flujo de escenas
    def start_new_game(self):
        self.gs.reset()
        self.player = Kael(self.audio, self.cfg)
        self.load_level(0)

    def load_level(self, idx):
        self.gs.nivel_actual = idx
        self.level = Level(idx, self.player, self.cfg, self.gs, self.audio)
        self.audio.play_music(idx)
        self.state, self.intro_t = "intro", 0.0

    def open_settings(self, origin):
        self.settings_from = origin
        if origin == "pause":
            self.freeze = self.canvas.copy()
        self.menu = ui.build_settings_menu(self, self.close_settings)
        self.state = "settings"

    def close_settings(self):
        self.cfg.save()
        if self.settings_from == "pause":
            self.menu = ui.build_pause_menu(self)
            self.state = "pause"
        else:
            self.menu = ui.build_main_menu(self)
            self.state = "menu"

    def open_controls(self):
        self.menu = ui.ControlsMenu(self.cfg, self.audio, lambda: self._back_to_settings())
        self.state = "controls"

    def _back_to_settings(self):
        self.menu = ui.build_settings_menu(self, self.close_settings)
        self.state = "settings"

    def pause(self):
        self.freeze = self.canvas.copy()
        self.menu = ui.build_pause_menu(self)
        self.state = "pause"

    def resume(self):
        self.state = "play"

    def to_menu(self):
        self.audio.stop_music()
        self.menu = ui.build_main_menu(self)
        self.state = "menu"

    def quit(self):
        self.cfg.save()
        self.running = False

    def handle_death(self):
        self.gs.muertes += 1
        self.gs.vidas -= 1
        if self.gs.vidas <= 0:
            self.freeze = self.canvas.copy()
            self.audio.stop_music()
            self.audio.play("gameover")
            self.menu = ui.build_end_menu(self, victory=False)
            self.state = "gameover"
        else:
            self.level.respawn_player()
            self.player.toast(f"Reapareces... te quedan {self.gs.vidas} vidas", 3.0)

    def handle_level_complete(self):
        self.gs.add_score(300)
        self.audio.play("victoria")
        if self.gs.nivel_actual >= len(LEVELS) - 1:
            self.freeze = self.canvas.copy()
            self.audio.stop_music()
            self.menu = ui.build_end_menu(self, victory=True)
            self.state = "victory"
        else:
            self.load_level(self.gs.nivel_actual + 1)

    # ------------------------------------------------------------ eventos
    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.quit()
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F1:
                self.cfg.debug = not self.cfg.debug
            elif event.key == pygame.K_F11:
                self.cfg.resolution = len(RESOLUTIONS) - 1 if RESOLUTIONS[self.cfg.resolution][0] else 0
                self.apply_resolution()

        if self.state == "play":
            if event.type == pygame.KEYDOWN and event.key in (self.cfg.key("pausa"), pygame.K_p):
                self.pause()
            else:
                self.player.handle_event(event)
        elif self.state == "intro":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.intro_t = INTRO_TIME
        else:
            mouse = None
            if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                mouse = self.to_logical(event.pos)
            self.menu.handle_event(event, mouse)

    # ------------------------------------------------------------ actualización y dibujo
    def update(self, dt):
        self.time += dt
        if self.state == "intro":
            self.intro_t += dt
            if self.intro_t >= INTRO_TIME:
                self.state = "play"
        elif self.state == "play":
            self.gs.tick(dt)
            self.level.update(dt)
            if not self.player.alive:
                self.handle_death()
            elif self.level.completed:
                self.handle_level_complete()

    def draw(self):
        c = self.canvas
        if self.state == "play":
            self.level.draw(c)
            self.hud.draw(c, self.gs, self.level, self.player, self.cfg)
        elif self.state == "intro":
            self.level.draw(c)
            a = 1.0 if self.intro_t < INTRO_TIME - 0.6 else max(0.0, (INTRO_TIME - self.intro_t) / 0.6)
            ui.draw_level_intro(c, self.gs.nivel_actual, self.level.name, self.level.stone_name, a)
        elif self.state in ("menu",) or (self.state in ("settings", "controls") and self.settings_from == "menu"):
            ui.draw_menu_bg(c, self.time)
            self.menu.draw(c, self.time)
        else:                                   # pausa / fin / ajustes desde pausa
            if self.freeze is not None:
                c.blit(self.freeze, (0, 0))
            ui.dim(c, 170)
            self.menu.draw(c, self.time)
        self._present()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 1 / 30)
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
    sys.exit()
