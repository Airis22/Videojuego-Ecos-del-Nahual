# Ecos del Nahual

Plataformas y acción 2D en Python + Pygame + Tiled (pytmx). Kael, joven guardián, recorre cinco
regiones sagradas para recuperar las Piedras Elementales antes del eclipse.

## Ejecutar
```bash
pip install -r requirements.txt
python tools/generate_levels.py
python main.py
python tests/smoke_test.py 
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