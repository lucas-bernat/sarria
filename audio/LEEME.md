# Volver a Sarrià · sonido para la cámara

`Volver-a-Sarria.wav` dura 24 segundos exactos. El primer fotograma del vídeo coincide con la primera muestra. El archivo es estéreo PCM de 16 bits a 48 kHz, con 1.152.000 muestras por canal. La mezcla mide −23,94 LUFS integrados y su pico estimado con sobremuestreo 4× es −3,50 dBTP.

La visita al estadio vacío es una recreación sonora. Las grabaciones de partida proceden de otros lugares. No hay música, cánticos ni voces añadidas.

| Tiempo (s) | Acción y sonido |
| --- | --- |
| 0–4 | Vista aérea, ciudad a lo lejos y un breve vuelo de golondrinas. |
| 4–8,5 | Ocho pasos de aproximación a la puerta, con tráfico lateral. |
| 8,5–10,6 | Cuatro pasos en el corredor. La fachada amortigua la calle. |
| 10,6–18,2 | Dieciocho apoyos al subir. Las reflexiones del hormigón decaen al salir. |
| 18,2–24 | Cuatro pasos que se detienen antes de 20,8 s. Vuelve el aire de la grada y se oye otro vuelo. |

## Grabaciones y licencia

Joseph Sardin publicó las tres tomas en BigSoundBank bajo CC0, según la ficha individual de cada una.

- [0606 · Step, Shoe on Stone Staircase](https://bigsoundbank.com/step-shoe-on-stone-staircase-s0606.html). Se aislaron 34 apoyos distintos y se ajustaron la cadencia, el timbre y la posición.
- [0123 · Under a highway bridge](https://bigsoundbank.com/under-a-highway-bridge-s0123.html). Se usaron dos fragmentos filtrados para situar el tráfico a distintas distancias.
- [3574 · Barn Swallows in the City #3](https://bigsoundbank.com/barn-swallows-in-the-city-3-s3574.html). Se aislaron dos fragmentos breves.

El generador sintetiza el aire, el roce de la ropa, el peso de las pisadas y las respuestas acústicas de la calle, el corredor y la grada. Las reverberaciones son una interpretación del espacio.

## Reproducción y control

Desde la raíz del repositorio, con Python 3.10 o posterior y NumPy, se puede verificar el WAV sin red o regenerarlo. La segunda orden usa curl para descargar las tomas que falten en `work/` y comprueba sus huellas SHA-256 antes de mezclarlas. Los originales quedan fuera de Git.

```sh
python3 audio/mezclar.py --verificar
python3 audio/mezclar.py --descargar
```
