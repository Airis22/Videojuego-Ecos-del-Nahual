"""Gestor de audio. Usa archivos de assets/ si existen y, si no, sintetiza sonidos.

Para reemplazar el audio sintético:
  - Música:  assets/music/nivel1.ogg ... nivel5.ogg   (también .mp3 / .wav)
  - Efectos: assets/sfx/<nombre>.wav  con nombre: disparo, salto, dano, item,
             victoria, gameover, enemigo_muerto, interruptor, puerta, sin_municion, menu
"""
import math
import os
import random
from array import array

import pygame

from settings import ASSETS_DIR

# nota = (frecuencia Hz (0 = silencio), duración s, volumen, deslizamiento Hz)
SFX = {
    "disparo": ([(900, 0.10, 0.45, -650)], "square"),
    "salto": ([(280, 0.14, 0.40, 380)], "triangle"),
    "dano": ([(220, 0.28, 0.55, -170)], "noise"),
    "item": ([(880, 0.07, 0.35, 0), (1320, 0.12, 0.35, 0)], "square"),
    "victoria": ([(523, 0.13, 0.4, 0), (659, 0.13, 0.4, 0), (784, 0.13, 0.4, 0), (1047, 0.45, 0.4, 0)], "triangle"),
    "gameover": ([(392, 0.22, 0.4, 0), (330, 0.22, 0.4, 0), (262, 0.22, 0.4, 0), (196, 0.7, 0.4, -40)], "square"),
    "enemigo_muerto": ([(420, 0.18, 0.5, -300)], "noise"),
    "interruptor": ([(220, 0.09, 0.4, 0), (330, 0.14, 0.4, 0)], "square"),
    "puerta": ([(90, 0.6, 0.55, -30)], "noise"),
    "sin_municion": ([(150, 0.07, 0.35, 0)], "square"),
    "menu": ([(640, 0.04, 0.3, 0)], "square"),
}

# (nota raíz Hz, escala en semitonos, duración de cada nota)
MUSIC = [
    (220.0, [0, 3, 5, 7, 10], 0.34),
    (196.0, [0, 2, 4, 7, 9], 0.30),
    (165.0, [0, 3, 5, 6, 10], 0.40),
    (262.0, [0, 2, 5, 7, 9], 0.26),
    (147.0, [0, 1, 5, 7, 8], 0.36),
]


class AudioManager:
    def __init__(self, cfg):
        self.cfg = cfg
        self.enabled = False
        self.sounds = {}
        self.music_cache = {}
        self.music_chan = None
        self.file_music = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _, self.channels = pygame.mixer.get_init()
            pygame.mixer.set_reserved(1)
            self.music_chan = pygame.mixer.Channel(0)
            self.enabled = True
        except pygame.error:
            return
        for name, (notes, wave) in SFX.items():
            self.sounds[name] = self._load_sfx(name) or self._to_sound(self._render(notes, wave))
        self.apply_volumes()

    # ------------------------------------------------------------ síntesis
    def _render(self, notes, wave):
        out = array("h")
        for freq, dur, vol, slide in notes:
            n = int(self.rate * dur)
            phase = 0.0
            for i in range(n):
                t = i / n
                if freq <= 0:
                    out.append(0)
                    continue
                phase += (freq + slide * t) / self.rate
                ph = phase % 1.0
                if wave == "square":
                    v = 1.0 if ph < 0.5 else -1.0
                elif wave == "triangle":
                    v = 4 * abs(ph - 0.5) - 1
                elif wave == "noise":
                    v = random.uniform(-1, 1)
                else:
                    v = math.sin(2 * math.pi * ph)
                env = min(1.0, t * 25) * (1 - t) ** 0.8
                out.append(int(v * env * vol * 32767))
        return out

    def _to_sound(self, samples):
        if self.channels == 2:
            st = array("h")
            for s in samples:
                st.extend((s, s))
            samples = st
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _load_sfx(self, name):
        path = os.path.join(ASSETS_DIR, "sfx", name + ".wav")
        if os.path.exists(path):
            try:
                return pygame.mixer.Sound(path)
            except pygame.error:
                return None
        return None

    def _synth_music(self, idx):
        rng = random.Random(1234 + idx)
        root, scale, step = MUSIC[idx % len(MUSIC)]
        mel, bass, pos = [], [], 3
        for _ in range(16):
            pos = max(0, min(9, pos + rng.choice([-2, -1, 0, 1, 2])))
            semis = scale[pos % len(scale)] + 12 * (pos // len(scale))
            freq = root * 2 ** (semis / 12) * 2
            mel.append((freq if rng.random() > 0.15 else 0, step, 0.20, 0))
        for k in range(8):
            semis = scale[(k * 2) % len(scale)]
            bass.append((root * 2 ** (semis / 12) / 2, step * 2, 0.22, 0))
        a, b = self._render(mel, "triangle"), self._render(bass, "square")
        n = min(len(a), len(b))
        mix = array("h", (max(-32767, min(32767, a[i] + b[i] // 2)) for i in range(n)))
        return self._to_sound(mix)

    # ------------------------------------------------------------ API pública
    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def play_music(self, idx):
        if not self.enabled:
            return
        self.stop_music()
        for ext in (".ogg", ".mp3", ".wav"):
            path = os.path.join(ASSETS_DIR, "music", f"nivel{idx + 1}{ext}")
            if os.path.exists(path):
                try:
                    pygame.mixer.music.load(path)
                    pygame.mixer.music.play(-1)
                    self.file_music = True
                    self.apply_volumes()
                    return
                except pygame.error:
                    pass
        if idx not in self.music_cache:
            self.music_cache[idx] = self._synth_music(idx)
        self.music_chan.play(self.music_cache[idx], loops=-1)
        self.apply_volumes()

    def stop_music(self):
        if not self.enabled:
            return
        self.music_chan.stop()
        if self.file_music:
            pygame.mixer.music.stop()
            self.file_music = False

    def apply_volumes(self):
        if not self.enabled:
            return
        self.music_chan.set_volume(self.cfg.music)
        pygame.mixer.music.set_volume(self.cfg.music)
        for s in self.sounds.values():
            s.set_volume(self.cfg.sfx)
