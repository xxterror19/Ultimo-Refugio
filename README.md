# ÚLTIMO REFUGIO

Survival horror 2D de vista cenital hecho con Python + pygame, basado en el
documento maestro v2.0 (paleta cerrada de 16 colores, estilo HD-2D pixel art).
Todos los gráficos se dibujan por código; no hay assets externos.

**Objetivo:** encuentra el antídoto CX-01 en el hospital (al este), derrota a
Paciente Cero y entrégaselo a Vasquez en el refugio.

## Controles
| Tecla | Acción |
|---|---|
| WASD / flechas | moverse |
| Shift | correr |
| Espacio | rodar (esquiva con invulnerabilidad) |
| Ratón + clic | apuntar / atacar / disparar |
| R | recargar |
| E | interactuar (cajas, Vasquez) |
| G | lanzar molotov / bomba casera |
| Q / rueda | cambiar de arma |
| I / C / M | inventario / crafteo / mapa |
| Esc | pausa (guardar desde aquí) |
| F11 | pantalla completa |

## Qué incluye
- Ciro, 7 zombis (Walker, Runner, Bloater, Crawler, Spitter, Brute, Paciente Cero) y variantes civiles.
- 8 armas cuerpo a cuerpo, 7 de fuego con munición, medicinas, agua, curas, infección, sangrado, sed y hambre.
- Inventario, crafteo (molotov, bomba, flechas, purificar agua…), tienda de Vasquez con trueque de chatarra.
- Clima (sol, lluvia, tormenta, niebla), ciclo día/noche, minimapa y mapa con niebla de guerra.
- Menú principal, pausa, guardado/continuar, intro, game over y final.

## Obtener el .exe
1. Sube el proyecto a GitHub (rama `main`).
2. Pestaña **Actions** → "Build EXE" → descarga `UltimoRefugio-windows` en *Artifacts*.
3. Para publicarlo en **Releases**: `git tag v0.1 && git push origin v0.1`.

## Probar en local
    pip install pygame
    python ultimo_refugio.py

## Pendiente respecto al documento
Sonido y música, pantalla de personaje/habilidades, base building, tienda de
sprites finales (los actuales son placeholders generados por código) y el resto
de cinemáticas.
