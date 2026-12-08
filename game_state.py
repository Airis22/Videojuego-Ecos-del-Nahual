"""Estado global del juego (Singleton): vidas, muertes, enemigos, puntaje, tiempo y nivel."""
from settings import LEVELS


class GameState:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.reset()
        return cls._instance

    def reset(self):
        self.vidas = 3
        self.muertes = 0
        self.enemigos_restantes = 0
        self.enemigos_derrotados = 0
        self.puntaje = 0
        self.tiempo = 0.0
        self.nivel_actual = 0          # índice 0..4

    def tick(self, dt):
        self.tiempo += dt

    def add_score(self, pts):
        self.puntaje += int(pts)

    @property
    def tiempo_txt(self):
        s = int(self.tiempo)
        return f"{s // 60:02d}:{s % 60:02d}"

    @property
    def nivel_nombre(self):
        return LEVELS[self.nivel_actual]["nombre"]

    def rows(self):
        """Filas (etiqueta, valor) para el tablero de estadísticas."""
        return [
            ("Nivel actual", f"{self.nivel_actual + 1}/{len(LEVELS)} - {self.nivel_nombre}"),
            ("Vidas", str(max(0, self.vidas))),
            ("Muertes", str(self.muertes)),
            ("Enemigos restantes", str(self.enemigos_restantes)),
            ("Enemigos derrotados", str(self.enemigos_derrotados)),
            ("Puntaje", str(self.puntaje)),
            ("Tiempo", self.tiempo_txt),
        ]
