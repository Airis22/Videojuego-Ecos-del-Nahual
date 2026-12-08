"""Prueba de humo sin ventana: carga los 5 niveles, simula frames y dibuja todo.

Uso:  python tests/smoke_test.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from enemies import ENEMY_CLASSES  # noqa: E402
import main  # noqa: E402
from settings import STATES  # noqa: E402
from sprites_factory import load_animations  # noqa: E402


class FakeKeys:
    def __init__(self, pressed):
        self.pressed = set(pressed)

    def __getitem__(self, k):
        return k in self.pressed


def run():
    g = main.Game()
    g.start_new_game()
    assert g.state == "intro"
    sprite_sizes = {"kael": g.player.rect.size}
    sprite_sizes.update((kind, cls.size) for kind, cls in ENEMY_CLASSES.items())
    for kind, size in sprite_sizes.items():
        for state in STATES:
            frames = load_animations(kind, size)[state]
            assert len({pygame.image.tobytes(frame, "RGBA") for frame in frames}) > 1, \
                f"{kind}/{state} no tiene cuadros animados"

    for idx in range(5):
        if idx:
            g.load_level(idx)
        lv = g.level
        print(f"Nivel {idx + 1}: {lv.name} | {lv.map_w}x{lv.map_h}px | enemigos={len(lv.enemies)} "
              f"objetos={len(lv.pickups)} puertas={len(lv.doors)} interruptores={len(lv.switches)} "
              f"plataformas={len(lv.platforms)} zonas={len(lv.zones)} spawn={lv.spawn}")
        g.state = "play"
        for f in range(240):
            keys = {pygame.K_RIGHT} if f % 90 < 70 else set()
            pygame.key.get_pressed = lambda k=keys: FakeKeys(k)
            if f % 40 == 0:
                g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
            if f % 55 == 0:
                g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_x))
            g.update(1 / 60)
            g.draw()
            if g.state != "play":
                break
    # menús y pantallas
    g.state = "play"
    g.pause(); g.draw()
    g.open_settings("pause"); g.draw()
    g.open_controls(); g.draw()
    g.gs.vidas = 1
    g.state = "play"; g.player.alive = False; g.update(1 / 60); g.draw()
    assert g.state == "gameover", g.state
    g.menu = main.ui.build_end_menu(g, True); g.state = "victory"; g.draw()
    g.to_menu(); g.draw()
    print("OK: sin errores")


if __name__ == "__main__":
    run()
