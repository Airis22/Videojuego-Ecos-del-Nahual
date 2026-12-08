"""Constantes globales y preferencias del jugador (se guardan en config.json)."""
import json
import os

import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

TITLE = "Ecos del Nahual"
VIEW_W, VIEW_H = 960, 540          # resolución lógica (se escala a la ventana)
FPS = 60
TILE = 32
GRAVITY = 1800.0
MAX_FALL = 950.0
STATES = ("idle", "walk", "jump", "attack", "hurt")

WHITE = (240, 236, 224)
BLACK = (10, 10, 14)
GOLD = (240, 190, 70)
JADE = (60, 200, 140)
RED = (210, 60, 60)
GREY = (120, 120, 130)

LEVELS = [
    {"nombre": "Bosque de Niebla", "archivo": "nivel1.tmx", "piedra": "Piedra de Tierra", "fondo": "#2f4f46"},
    {"nombre": "Ruinas Sumergidas", "archivo": "nivel2.tmx", "piedra": "Piedra de Agua", "fondo": "#1f4d63"},
    {"nombre": "Cavernas de Obsidiana", "archivo": "nivel3.tmx", "piedra": "Piedra de Obsidiana", "fondo": "#1b1426"},
    {"nombre": "Puente de los Vientos", "archivo": "nivel4.tmx", "piedra": "Piedra de Viento", "fondo": "#5b86a8"},
    {"nombre": "Santuario del Eclipse", "archivo": "nivel5.tmx", "piedra": "Piedra del Eclipse", "fondo": "#3a1420"},
]

# (ancho, alto); (0, 0) = pantalla completa
RESOLUTIONS = [(960, 540), (1280, 720), (1600, 900), (0, 0)]

# vida del jugador, multiplicador de vida y de daño de los enemigos
DIFFICULTIES = {
    "Fácil": {"player_hp": 7, "enemy_hp": 0.6, "enemy_dmg": 0.5},
    "Normal": {"player_hp": 5, "enemy_hp": 1.0, "enemy_dmg": 1.0},
    "Difícil": {"player_hp": 3, "enemy_hp": 1.5, "enemy_dmg": 1.5},
}

DEFAULT_CONTROLS = {
    "izquierda": pygame.K_LEFT, "derecha": pygame.K_RIGHT, "saltar": pygame.K_SPACE,
    "disparar": pygame.K_x, "usar": pygame.K_f, "descartar": pygame.K_g,
    "anterior": pygame.K_q, "siguiente": pygame.K_e, "pausa": pygame.K_ESCAPE,
}
CONTROL_LABELS = {
    "izquierda": "Mover izquierda", "derecha": "Mover derecha", "saltar": "Saltar",
    "disparar": "Disparar cerbatana", "usar": "Usar objeto", "descartar": "Descartar objeto",
    "anterior": "Objeto anterior", "siguiente": "Objeto siguiente", "pausa": "Pausa",
}


class Settings:
    """Preferencias del jugador: volumen, resolución, dificultad y controles."""

    def __init__(self):
        self.music = 0.5
        self.sfx = 0.7
        self.resolution = 0
        self.difficulty = "Normal"
        self.controls = dict(DEFAULT_CONTROLS)
        self.debug = False

    def key(self, action):
        return self.controls[action]

    def key_name(self, action):
        return pygame.key.name(self.controls[action]).upper()

    def load(self):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            return
        self.music = min(1.0, max(0.0, float(d.get("music", self.music))))
        self.sfx = min(1.0, max(0.0, float(d.get("sfx", self.sfx))))
        self.resolution = int(d.get("resolution", 0)) % len(RESOLUTIONS)
        if d.get("difficulty") in DIFFICULTIES:
            self.difficulty = d["difficulty"]
        for action, code in d.get("controls", {}).items():
            if action in DEFAULT_CONTROLS and isinstance(code, int):
                self.controls[action] = code

    def save(self):
        data = {"music": self.music, "sfx": self.sfx, "resolution": self.resolution,
                "difficulty": self.difficulty, "controls": self.controls}
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass


CFG = Settings()
CFG.load()
