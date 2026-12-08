# Ecos del Nahual

Plataformas y acción 2D en Python + Pygame + Tiled (pytmx). Kael, joven guardián, recorre cinco
regiones sagradas para recuperar las Piedras Elementales antes del eclipse.

## Ejecutar
```bash
pip install -r requirements.txt
python tools/generate_levels.py    # (solo si falta assets/maps/*.tmx) crea los 5 niveles
python main.py
python tests/smoke_test.py         # prueba rápida sin ventana
```

## Controles (remapeables en Configuración > Controles)
| Acción | Tecla |
|---|---|
| Mover | Flechas o A / D |
| Saltar | Espacio (o W / ↑) — con la Pluma de Quetzal: doble salto |
| Disparar cerbatana | X (gasta 1 dardo) |
| Inventario | Q / E o teclas 1-6 para seleccionar · F usar · G descartar pila |
| Pausa | Esc (o P) |
| Depuración | F1 (muestra el estado del Chamán) · F11 pantalla completa |

## Estructura
```
ecos_del_nahual/
├── main.py              bucle principal y escenas (menú, intro, juego, pausa, game over, victoria)
├── settings.py          constantes, niveles, dificultades, controles y config.json
├── game_state.py        GameState (Singleton): vidas, muertes, enemigos, puntaje, tiempo, nivel
├── level_manager.py     carga pytmx, cámara suave, colisiones, puertas, interruptores, plataformas
├── actor.py             base de física/animación/vida
├── player.py            Kael + dardos
├── enemies.py           5 enemigos, patrullaje A-B, waypoints y FSM
├── items_inventory.py   objetos recolectables + inventario
├── ui.py                menús, configuración, HUD, tablero de estadísticas
├── audio.py             música por nivel y SFX (sintéticos o desde assets/)
├── sprites_factory.py   spritesheets o placeholders geométricos
├── tools/generate_levels.py   genera los .tmx y tilesets
├── tests/smoke_test.py
└── assets/{maps,tilesets,sprites,music,sfx}
```

## Reemplazar assets
- **Sprites**: `assets/sprites/<tipo>.png`, 5 filas (idle, walk, jump, attack, hurt) × 4 columnas.
  Tipos: `kael, espectro, murcielago, guerrero, serpiente, chaman`.
- **Música**: `assets/music/nivel1.ogg … nivel5.ogg` (o .mp3/.wav).
- **SFX**: `assets/sfx/<nombre>.wav` con `disparo, salto, dano, item, victoria, gameover, enemigo_muerto, interruptor, puerta, sin_municion, menu`.

## Cómo preparar un mapa en Tiled
Mapa ortogonal, tiles de 32×32. **Los nombres de capa no distinguen mayúsculas/minúsculas.**
En cada objeto agrega la propiedad personalizada `tipo` (string); el código no depende de la versión de Tiled.

**Propiedades del mapa** (opcionales): `nombre` (string), `fondo` (string, p. ej. `#2f4f46`).

**Capas de tiles**
| Capa | Uso |
|---|---|
| `Fondo` | decoración detrás de todo (opcional) |
| `Suelo` | **sólida**: cualquier tile pintado colisiona (también sirve `Colisiones`) |
| `Decoracion` | solo visual |
| `Peligros` | púas: dañan al jugador al tocarlas |

**Capas de objetos**
| Capa | Objeto | `tipo` | Propiedades |
|---|---|---|---|
| `Jugador` | punto en el suelo | `spawn` | — |
| `Enemigos` | punto en el suelo (pies) | `espectro`, `guerrero`, `murcielago`, `serpiente`, `chaman` | `limite_izq`, `limite_der` (int px, patrulla A-B); `ruta` (string = nombre de un polilínea de `Waypoints`, para murciélago y serpiente) |
| `Waypoints` | **polilínea** con `name` = nombre de la ruta | `ruta` | puntos = centros por donde vuela. (Alternativa: puntos con propiedades `ruta` y `orden`) |
| `Objetos` | punto en el centro del objeto | `cacao`, `dardos`, `llave`, `pluma`, `piedra` | `cantidad` (int, opcional) |
| `Interruptores` | rectángulo | `interruptor` | `objetivo` (nombre de la puerta o plataforma), `modo`: `suelo` (se pisa), `presion` (activo mientras se pisa) o `disparo` (con dardo) |
| `Puertas` | rectángulo | `mecanismo` (sólida hasta que su interruptor se activa) o `salida` (altar de salida) | `name` = identificador que usa `objetivo`. La `salida` requiere Llave de Jade + Piedra Elemental |
| `Plataformas` | rectángulo | `plataforma` | `dx`, `dy` (px de recorrido), `velocidad` (px/s), `siempre` (`true` = siempre activa; si no, la activa un interruptor con `objetivo` = su `name`) |
| `Tutorial` | rectángulo | `tutorial` | `mensaje` (string). Admite `{izquierda} {derecha} {saltar} {disparar} {usar} {descartar} {anterior} {siguiente}` que se sustituyen por las teclas actuales |

Notas: el último nivel (5) termina el juego al cruzar su `salida`. Guarda el mapa como
`assets/maps/nivelN.tmx` (el nombre de archivo se configura en `settings.LEVELS`) y
el tileset puede ser cualquier imagen (embebido en el .tmx).

## Requisitos del curso cubiertos
5 niveles Tiled/pytmx con transición por salida · jugador y 5 enemigos animados por estado · 3 patrullajes
(A-B, waypoints, FSM) · colisiones con escenario, enemigos y de enemigos al jugador · vida, daño, reaparición
y game over · `GameState` · tablero en pausa/derrota/victoria · audio por nivel y SFX · recolección y pérdida de
objetos · extras: configuración (volumen, resolución, controles, dificultad), inventario visual, puzzles
(interruptores, puertas, plataformas móviles), tutorial interactivo y cámara dinámica.
