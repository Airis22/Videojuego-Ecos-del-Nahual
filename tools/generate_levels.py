"""Genera los 5 niveles .tmx (y sus tilesets .png) listos para abrir y editar en Tiled.

Uso (desde la carpeta del proyecto):   python tools/generate_levels.py
Los mapas resultantes siguen exactamente la estructura de capas/propiedades que lee
level_manager.py (ver README.md). Puedes retocarlos en Tiled o reemplazarlos por los tuyos.
"""
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "assets", "maps")
TILESETS = os.path.join(ROOT, "assets", "tilesets")
T, H, G = 32, 20, 17          # tamaño de tile, alto del mapa en tiles, fila de la superficie del suelo

THEMES = [
    dict(base=(86, 62, 44), top=(70, 150, 78), brick=(128, 120, 108)),    # bosque
    dict(base=(52, 78, 92), top=(60, 150, 160), brick=(110, 140, 150)),   # ruinas sumergidas
    dict(base=(44, 36, 58), top=(90, 70, 120), brick=(76, 66, 96)),       # obsidiana
    dict(base=(120, 100, 84), top=(160, 190, 210), brick=(150, 130, 100)),  # viento
    dict(base=(90, 40, 44), top=(220, 150, 60), brick=(140, 80, 70)),     # eclipse
]


# ---------------------------------------------------------------- tileset
def make_tileset(idx):
    th = THEMES[idx]
    rnd = random.Random(idx)
    s = pygame.Surface((T * 8, T), pygame.SRCALPHA)

    def dark(c, k=0.75):
        return tuple(int(v * k) for v in c)

    # 1 tierra
    pygame.draw.rect(s, th["base"], (0, 0, T, T))
    for _ in range(14):
        pygame.draw.rect(s, dark(th["base"]), (rnd.randrange(T - 3), rnd.randrange(T - 3), 3, 2))
    # 2 superficie
    pygame.draw.rect(s, th["base"], (T, 0, T, T))
    pygame.draw.rect(s, th["top"], (T, 0, T, 9))
    pygame.draw.rect(s, dark(th["top"]), (T, 9, T, 2))
    # 3 ladrillo / plataforma
    pygame.draw.rect(s, th["brick"], (2 * T, 0, T, T))
    pygame.draw.rect(s, dark(th["brick"], 0.6), (2 * T, 0, T, T), 2)
    pygame.draw.line(s, dark(th["brick"], 0.6), (2 * T, T // 2), (3 * T, T // 2), 2)
    pygame.draw.line(s, dark(th["brick"], 0.6), (2 * T + T // 2, 0), (2 * T + T // 2, T // 2), 2)
    # 4 decoración: hierba
    for k in range(5):
        pygame.draw.line(s, th["top"], (3 * T + 6 + k * 5, T), (3 * T + 4 + k * 5, T - 10 - (k % 2) * 5), 2)
    # 5 decoración: cristal / piedra
    pygame.draw.polygon(s, dark(th["brick"], 1.1), [(4 * T + 6, T), (4 * T + 14, 8), (4 * T + 24, T)])
    # 6 muro de fondo
    pygame.draw.rect(s, dark(th["base"], 0.5), (5 * T, 0, T, T))
    pygame.draw.rect(s, dark(th["base"], 0.4), (5 * T, 0, T, T), 1)
    # 7 púas hacia arriba
    for k in range(3):
        x = 6 * T + k * 10 + 1
        pygame.draw.polygon(s, (200, 200, 210), [(x, T), (x + 5, 12), (x + 10, T)])
    # 8 estalactita
    pygame.draw.polygon(s, dark(th["brick"], 0.9), [(7 * T + 4, 0), (7 * T + 28, 0), (7 * T + 16, T - 2)])
    os.makedirs(TILESETS, exist_ok=True)
    pygame.image.save(s, os.path.join(TILESETS, f"tiles_{idx + 1}.png"))


# ---------------------------------------------------------------- constructor de niveles
class Builder:
    LAYERS = ("Fondo", "Suelo", "Decoracion", "Peligros")
    OBJ_LAYERS = ("Jugador", "Enemigos", "Waypoints", "Objetos", "Interruptores", "Puertas", "Plataformas", "Tutorial")

    def __init__(self, nombre, fondo, theme, w):
        self.nombre, self.fondo, self.theme, self.w = nombre, fondo, theme, w
        self.grid = {n: [[0] * w for _ in range(H)] for n in self.LAYERS}
        self.objs = {n: [] for n in self.OBJ_LAYERS}
        self.next_id = 1

    # --- tiles (coordenadas en tiles)
    def ground(self, x0, x1, top=G):
        for x in range(x0, x1):
            for y in range(top, H):
                self.grid["Suelo"][y][x] = 2 if y == top else 1

    def plat(self, x, y, n, gid=3):
        for i in range(n):
            self.grid["Suelo"][y][x + i] = gid

    def block(self, x0, y0, x1, y1, gid=1, layer="Suelo"):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.grid[layer][y][x] = gid

    def spikes(self, x, y, n):
        for i in range(n):
            self.grid["Peligros"][y][x + i] = 7

    def deco(self, seed):
        rnd = random.Random(seed)
        for x in range(self.w):
            if self.grid["Suelo"][G][x] == 2 and rnd.random() < 0.14:
                self.grid["Decoracion"][G - 1][x] = rnd.choice((4, 4, 5))

    def cave(self):
        self.block(0, 0, self.w, 3, 1)
        rnd = random.Random(5)
        for x in range(2, self.w - 2, 5):
            self.block(x, 3, x + rnd.choice((1, 2)), 3 + rnd.randrange(1, 4), 8, "Decoracion")
        self.block(0, 3, self.w, G, 6, "Fondo")

    # --- objetos (pixeles; helpers en tiles)
    def _add(self, layer, name, typ, x, y, w=0, h=0, props=None, shape=None):
        self.objs[layer].append(dict(id=self.next_id, name=name, type=typ, x=x, y=y, w=w, h=h,
                                     props=dict(props or {}, tipo=typ), shape=shape))
        self.next_id += 1

    def spawn(self, tx, ty=G):
        self._add("Jugador", "spawn", "spawn", tx * T + T // 2, ty * T)

    def enemy(self, kind, tx, ty=G, izq=96, der=96, ruta=None):
        props = {"limite_izq": izq, "limite_der": der}
        if ruta:
            props["ruta"] = ruta
        self._add("Enemigos", kind, kind, tx * T + T // 2, ty * T, props=props)

    def route(self, name, pts):
        px = [(x * T + T // 2, y * T + T // 2) for x, y in pts]
        self._add("Waypoints", name, "ruta", px[0][0], px[0][1],
                  shape=("polyline", [(x - px[0][0], y - px[0][1]) for x, y in px]))

    def item(self, kind, tx, ty=G, qty=1):
        self._add("Objetos", kind, kind, tx * T + T // 2, ty * T - 14, props={"cantidad": qty})

    def switch(self, tx, ty, objetivo, modo):
        if modo == "disparo":
            self._add("Interruptores", f"int_{self.next_id}", "interruptor", tx * T + 4, ty * T - 32, 24, 32,
                      {"objetivo": objetivo, "modo": modo})
        else:
            self._add("Interruptores", f"int_{self.next_id}", "interruptor", tx * T, ty * T - 10, T, 10,
                      {"objetivo": objetivo, "modo": modo})

    def door(self, tx, name, rows=4, ty=G):
        self._add("Puertas", name, "mecanismo", tx * T, (ty - rows) * T, T, rows * T)

    def exit(self, tx, ty=G):
        self._add("Puertas", "salida", "salida", tx * T, (ty - 3) * T, 2 * T, 3 * T)

    def mplat(self, name, tx, ty, n, dx, dy, speed=70, siempre=False):
        self._add("Plataformas", name, "plataforma", tx * T, ty * T, n * T, 16,
                  {"dx": dx, "dy": dy, "velocidad": speed, "siempre": "true" if siempre else "false"})

    def tutorial(self, x0, x1, msg):
        self._add("Tutorial", f"tuto_{self.next_id}", "tutorial", x0 * T, 0, (x1 - x0) * T, H * T, {"mensaje": msg})

    # --- exportación a TMX
    def to_tmx(self, idx):
        o = []
        o.append(f'<?xml version="1.0" encoding="UTF-8"?>')
        o.append(f'<map version="1.10" tiledversion="1.10.2" orientation="orthogonal" renderorder="right-down" '
                 f'width="{self.w}" height="{H}" tilewidth="{T}" tileheight="{T}" infinite="0" '
                 f'nextlayerid="20" nextobjectid="{self.next_id + 1}">')
        o.append(' <properties>')
        o.append(f'  <property name="nombre" value="{self.nombre}"/>')
        o.append(f'  <property name="fondo" value="{self.fondo}"/>')
        o.append(' </properties>')
        o.append(f' <tileset firstgid="1" name="tiles_{idx + 1}" tilewidth="{T}" tileheight="{T}" tilecount="8" columns="8">')
        o.append(f'  <image source="../tilesets/tiles_{idx + 1}.png" width="{T * 8}" height="{T}"/>')
        o.append(' </tileset>')
        lid = 1
        for name in self.LAYERS:
            o.append(f' <layer id="{lid}" name="{name}" width="{self.w}" height="{H}">')
            o.append('  <data encoding="csv">')
            o.append(",\n".join(",".join(str(v) for v in row) for row in self.grid[name]))
            o.append('</data>')
            o.append(' </layer>')
            lid += 1
        for name in self.OBJ_LAYERS:
            o.append(f' <objectgroup id="{lid}" name="{name}">')
            lid += 1
            for ob in self.objs[name]:
                attrs = f'id="{ob["id"]}" name="{ob["name"]}" type="{ob["type"]}" x="{ob["x"]}" y="{ob["y"]}"'
                if ob["w"] or ob["h"]:
                    attrs += f' width="{ob["w"]}" height="{ob["h"]}"'
                o.append(f'  <object {attrs}>')
                o.append('   <properties>')
                for k, v in ob["props"].items():
                    typ = ' type="int"' if isinstance(v, int) and not isinstance(v, bool) else ''
                    o.append(f'    <property name="{k}"{typ} value="{v}"/>')
                o.append('   </properties>')
                if ob["shape"]:
                    pts = " ".join(f"{x},{y}" for x, y in ob["shape"][1])
                    o.append(f'   <polyline points="{pts}"/>')
                elif not (ob["w"] or ob["h"]):
                    o.append('   <point/>')
                o.append('  </object>')
            o.append(' </objectgroup>')
        o.append('</map>')
        return "\n".join(o)


# ---------------------------------------------------------------- los 5 niveles
def nivel1():
    b = Builder("Bosque de Niebla", "#2f4f46", 0, 72)
    b.ground(0, 12)
    b.ground(15, 72)
    b.spawn(3)
    b.tutorial(1, 8, "Muévete con {izquierda} / {derecha} (o A / D).")
    b.tutorial(8, 15, "Pulsa {saltar} para saltar. Mantén la tecla para saltar más alto. ¡Cuidado con el vacío!")
    b.item("dardos", 18, qty=10)
    b.tutorial(16, 24, "Recogiste dardos de obsidiana. Pulsa {disparar} para disparar con la cerbatana (gasta 1 dardo).")
    b.enemy("espectro", 27, izq=96, der=96)
    b.tutorial(24, 30, "¡Un Espectro de Barro! Dispárale o salta sobre su cabeza.")
    b.item("cacao", 31)
    b.tutorial(30, 36, "Inventario: {anterior} / {siguiente} o las teclas 1-6 seleccionan. {usar} usa el objeto (la semilla de cacao cura) y {descartar} lo tira.")
    b.switch(36, G, "puerta1", "disparo")
    b.door(42, "puerta1", 4)
    b.tutorial(36, 42, "Un interruptor de piedra: ¡dispárale para abrir la puerta bloqueada!")
    b.plat(46, 14, 3)
    b.plat(50, 11, 3)
    b.item("llave", 51, 11)
    b.item("pluma", 54)
    b.enemy("espectro", 58, izq=64, der=64)
    b.item("piedra", 62)
    b.tutorial(60, 66, "Necesitas la Llave de Jade y la Piedra Elemental para abrir la salida del nivel.")
    b.exit(67)
    b.deco(1)
    return b


def nivel2():
    b = Builder("Ruinas Sumergidas", "#1f4d63", 1, 80)
    b.ground(0, 20)
    b.ground(45, 80)
    b.spawn(3)
    b.item("dardos", 8, qty=8)
    b.plat(22, 15, 3)
    b.plat(28, 14, 3)
    b.plat(34, 15, 3)
    b.plat(40, 14, 3)
    b.route("bat1", [(23, 11), (41, 11), (41, 12), (23, 12)])
    b.enemy("murcielago", 23, 11, ruta="bat1")
    b.item("cacao", 29, 14)
    b.item("cacao", 47)
    b.enemy("espectro", 50, izq=96, der=96)
    b.plat(52, 14, 3)
    b.plat(56, 11, 3)
    b.item("llave", 57, 11)
    b.enemy("guerrero", 58, izq=64, der=64)
    b.spikes(62, G - 1, 2)
    b.switch(65, G, "puerta2", "suelo")
    b.door(70, "puerta2", 4)
    b.item("pluma", 67)
    b.item("piedra", 74)
    b.exit(77)
    b.deco(2)
    return b


def nivel3():
    b = Builder("Cavernas de Obsidiana", "#1b1426", 2, 88)
    b.cave()
    b.ground(0, 19)
    b.ground(22, 40)
    b.ground(50, 88)
    b.spawn(3)
    b.item("dardos", 10, qty=10)
    b.enemy("espectro", 27, izq=64, der=64)
    b.item("cacao", 31)
    b.switch(36, G, "puente3", "suelo")
    b.mplat("puente3", 40, G, 3, 224, 0, 70)
    b.route("bat2", [(41, 11), (49, 11), (49, 12), (41, 12)])
    b.enemy("murcielago", 41, 11, ruta="bat2")
    b.item("pluma", 52)
    b.item("cacao", 53)
    b.spikes(55, G - 1, 2)
    b.enemy("chaman", 60, izq=96, der=96)
    b.plat(64, 14, 3)
    b.plat(68, 11, 3)
    b.item("llave", 69, 11)
    b.route("bat3", [(62, 10), (72, 10), (72, 12), (62, 12)])
    b.enemy("murcielago", 62, 10, ruta="bat3")
    b.switch(72, G, "puerta3", "disparo")
    b.door(75, "puerta3", 4)
    b.enemy("guerrero", 80, izq=64, der=64)
    b.item("piedra", 78)
    b.exit(84)
    b.deco(3)
    return b


def nivel4():
    b = Builder("Puente de los Vientos", "#5b86a8", 3, 96)
    b.ground(0, 14)
    b.ground(84, 96)
    for x, y, n in ((15, 15, 4), (21, 15, 4), (27, 14, 3), (32, 14, 5), (39, 15, 3), (44, 13, 3),
                    (49, 13, 5), (56, 14, 3), (61, 15, 3), (66, 14, 3), (70, 14, 4), (76, 13, 3), (81, 15, 2)):
        b.plat(x, y, n)
    b.spawn(3)
    b.item("dardos", 8, qty=10)
    b.item("dardos", 22, 15, qty=8)
    b.item("cacao", 28, 14)
    b.item("pluma", 40, 15)
    b.route("ser1", [(22, 10), (36, 10), (36, 12), (22, 12)])
    b.enemy("serpiente", 22, 10, ruta="ser1")
    b.enemy("guerrero", 34, 14, izq=40, der=40)
    b.enemy("chaman", 51, 13, izq=48, der=48)
    b.route("ser2", [(48, 9), (70, 9), (70, 11), (48, 11)])
    b.enemy("serpiente", 48, 9, ruta="ser2")
    b.item("cacao", 62, 15)
    b.item("llave", 71, 14)
    b.switch(77, 13, "puerta4", "disparo")
    b.door(88, "puerta4", 4)
    b.item("piedra", 91)
    b.exit(93)
    return b


def nivel5():
    b = Builder("Santuario del Eclipse", "#3a1420", 4, 100)
    b.cave()
    b.ground(0, 30)
    b.plat(32, 15, 3)
    b.ground(36, 84)
    b.ground(92, 100)
    b.spawn(3)
    b.item("dardos", 8, qty=10)
    b.item("cacao", 38)
    b.item("pluma", 40)
    b.item("dardos", 44, qty=10)
    b.enemy("espectro", 42, izq=64, der=64)
    b.enemy("espectro", 50, izq=64, der=64)
    b.route("bat5", [(40, 12), (54, 12), (54, 13), (40, 13)])
    b.enemy("murcielago", 40, 12, ruta="bat5")
    b.plat(44, 14, 3)
    b.plat(48, 11, 3)
    b.item("llave", 49, 11)
    b.switch(58, G, "puerta5", "suelo")
    b.door(62, "puerta5", 4)
    b.item("cacao", 60)
    b.enemy("guerrero", 66, izq=64, der=64)
    b.enemy("guerrero", 72, izq=64, der=64)
    b.item("cacao", 70)
    b.enemy("chaman", 77, izq=96, der=96)
    b.switch(82, G, "mp5", "disparo")
    b.mplat("mp5", 84, G, 3, 160, 0, 70)
    b.route("ser5", [(85, 11), (91, 11), (91, 13), (85, 13)])
    b.enemy("serpiente", 85, 11, ruta="ser5")
    b.enemy("chaman", 94, izq=48, der=64)
    b.item("piedra", 96)
    b.exit(97)
    return b


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    os.makedirs(MAPS, exist_ok=True)
    for i, fn in enumerate((nivel1, nivel2, nivel3, nivel4, nivel5)):
        make_tileset(i)
        with open(os.path.join(MAPS, f"nivel{i + 1}.tmx"), "w", encoding="utf-8") as f:
            f.write(fn().to_tmx(i))
        print(f"nivel{i + 1}.tmx generado")


if __name__ == "__main__":
    main()
