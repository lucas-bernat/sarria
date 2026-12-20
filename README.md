# Volver a Sarrià

**Barcelona · RCD Espanyol · Temporada 1996/97**

Maqueta de estudio 01 para Blender 4.4. La visita empieza en la calle, atraviesa la entrada de Preferència, sube dieciocho escalones y sale a la grada con el marcador de Gol Sud a la izquierda.

![Sarrià y el barrio de Can Ràbia](renders/Sarria-01.png)

[Descargar la maqueta](https://github.com/lucas-bernat/sarria/raw/refs/heads/main/Sarria-1997.blend) · [Ver el vídeo de 24 segundos](https://github.com/lucas-bernat/sarria/raw/refs/heads/main/Volver-a-Sarria.mp4) · [Abrir la galería](renders/) · [Consultar la recreación sonora](audio/LEEME.md)

## Mirar alrededor

[Descarga el visor de 360°](https://github.com/lucas-bernat/sarria/raw/refs/heads/main/Sarria-360.html) y abre el archivo **Sarria-360.html** en el navegador. Las tres vistas están incluidas y funcionan sin servidor. Arrastra para girar, usa la rueda o los botones para cambiar el zoom y pulsa **R** para volver a centrar. Las teclas **1, 2 y 3** cambian entre tribuna, Preferència y césped. Las imágenes son renders de la propia escena.

## Entrar en el estadio

Abre **Sarria-1997.blend**. El cielo y la pista de sonido están empaquetados. La vista inicial muestra la geometría con colores de material para que puedas moverte con fluidez. Pulsa **Espacio** para reproducir el recorrido. Con **F12** se calcula el fotograma actual en Cycles, con sus texturas e iluminación.

Para hacer la visita a tu ritmo en macOS, descarga el proyecto completo, descomprímelo y abre **Visitar-Sarria.command**. El lanzador usa Blender desde Aplicaciones. También puedes abrir Blender con el archivo y ejecutar **visita.py** desde su editor de texto. El controlador es temporal y no instala extensiones.

| Control | Acción |
| --- | --- |
| W / S o ↑ / ↓ | Avanzar y retroceder por la entrada, la escalera y la bajada hacia la primera fila |
| Mayús | Acelerar |
| 2 y después A / D | Recorrer lateralmente 49,55 m de la pasarela. W / S vuelven al eje de la escalera |
| Arrastrar con el botón izquierdo | Girar la mirada |
| ← / →, I / K, R | Girar, mirar arriba o abajo y volver a centrar |
| 1, 2, 3 | Ir a la puerta, la pasarela o la primera fila |
| 4 a 9 | Ver Gol Sud, la visera, la tribuna de pie, el césped, el banquillo y la vista aérea |
| Esc | Volver a la vista original. Para repetir, pulsa F3 y busca «Visita de Sarrià» |

El paseo se hace en primera persona sobre dos recorridos de la maqueta, en modo sólido. La animación con sonido y la navegación manual son modos independientes. Quedan para una fase posterior el personaje visible, la circulación libre por el recinto y el público.

## Las vistas

![Desde la grada cubierta](renders/Sarria-03.png)

[Gol Sud](renders/Sarria-02.png) · [La curva de Mitre](renders/Sarria-06.png) · [El marcador](renders/Sarria-11.png) · [La entrada](renders/Sarria-14.png) · [La salida a la grada](renders/Sarria-16.png) · [El banquillo](renders/Sarria-17.png)

Hay 23 cámaras en la colección **00 Vistas y luz**. Para cambiar de punto de vista, selecciona otra cámara en el listado de objetos y usa **Vista → Cámaras → Establecer objeto activo como cámara** en la vista 3D.

- **12** ofrece un sobrevuelo continuo de diez segundos en los fotogramas 1–240.
- **13** contiene el vídeo completo a 24 fps. El plano aéreo ocupa los fotogramas 1–96. En el 97 se llega a la fachada, en el 255 comienza la escalera y en el 438 se alcanza la grada.
- **18**, **22** y **23** son cámaras esféricas desde la tribuna, Preferència y el centro del campo. Se renderizan con Cycles en formato 2:1.
- **09** muestra la [planta en los ejes del estadio](renders/Sarria-09.png). **21** muestra la [planta orientada a norte](renders/Sarria-21.png) con el encuadre de la ortofoto de 1994.

## Qué sabemos y qué hemos interpretado

El estadio está modelado en metros. El círculo central fija el origen. El eje X positivo apunta a Gol Sud y el eje Y positivo al lateral cubierto. Se ha reconstruido el campo vacío con luz de tarde, sin intentar reproducir el minuto concreto de un partido.

| Elemento | Base y grado de certeza |
| --- | --- |
| Planta y orientación | Ortofoto del ICGC del 1 de junio de 1994. Centro estimado en 427538,5 E y 4582779 N, EPSG:25831. Eje longitudinal ≈ 41,5° en sentido horario desde el este de cuadrícula. |
| Tribunas | Las vistas de época distinguen la visera recta de Preferència con bloques blanquiazules y la tribuna curva descubierta con localidades de pie en la parte alta. La sección construida se aproxima con documentos de distintas reformas. |
| Fondos | Se han diferenciado la curva de General Mitre y el fondo con el marcador, la cabina y la publicidad de Buckler. Las alturas de las torres y los encuentros entre gradas se han estimado a partir de las fotografías. |
| Campo y asientos | Se ha trabajado con 105 × 70 m como hipótesis. Las 10.620 butacas modeladas son un recuento geométrico. El estadio también tenía localidades de pie. |
| Pasillo y ciudad | La escalera es una ruta plausible que se ha comprobado en 3D. La puerta, los acabados, las fincas, los anexos, los vehículos, la utilería y algunos anuncios son aproximaciones. El barrio lejano es escenografía. |

Para la revisión siguiente conviene contrastar la salida inferior de Preferència, el perfil del anexo de Gol Sud y los rótulos de la última temporada con fotografías fechadas. La longitud del paso, las alturas libres y el número de asientos se refieren a este modelo.

## Fuentes y créditos

- © Institut Cartogràfic i Geològic de Catalunya. [Ortofoto territorial](https://www.icgc.cat/es/Geoinformacion-y-mapas/Datos-y-productos/Imagen/Ortofoto-Territorial), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Recorte de 370 × 308 m para la cámara 21](https://geoserveis.icgc.cat/servei/catalunya/orto-territorial/wms?REQUEST=GetMap&VERSION=1.3.0&SERVICE=WMS&CRS=EPSG:25831&BBOX=427348,4582606,427718,4582914&WIDTH=1110&HEIGHT=924&LAYERS=ortofoto_blanc_i_negre_1994-1997&STYLES=&FORMAT=image/jpeg). Se han interpretado los contornos y transformado las coordenadas a los ejes del estadio.
- Arquitectura Catalana, [ampliación y reforma de 1956](https://www.arquitecturacatalana.cat/es/obras/ampliacio-i-reforma-de-lestadi-de-sarria-del-rcd-espanyol). Eduardo Cruces, [«Estadios Sede»](https://doi.org/10.3989/ic.1981.v33.i333-334-335-336.2207), *Informes de la Construcción*, 1981, pp. 184–185.
- Estadios de España, [archivo de Sarrià](https://espanaestadios.com/2018/12/10/barcelona-estadi-de-sarria/), [vista aérea de 1996](https://espanaestadios.com/wp-content/uploads/2018/12/espanyol130120a.jpg) y [la última jornada desde la grada](https://espanaestadios.com/wp-content/uploads/2018/12/espanyol210615ilastgame.jpg). RTVE, [último partido oficial en Sarrià](https://img.rtve.es/imagenes/ultimo-partido-oficial-estadio-sarria/1594235427561.jpg).
- Cielo [Industrial Sunset 02 Pure Sky](https://polyhaven.com/a/industrial_sunset_02_puresky) de Sergej Majboroda y Jarod Guest, Poly Haven, CC0. La luz y el tratamiento atmosférico se ajustan en Blender.
- Sonido de estudio con [tres grabaciones CC0 de Joseph Sardin](audio/LEEME.md) y ambiente sintetizado. La banda sonora recrea la llegada al estadio vacío con 34 pisadas. Las grabaciones originales proceden de otros lugares.

## Reconstruir y comprobar

Desde la carpeta del proyecto, con Blender 4.4. En macOS sustituye `blender` por `/Applications/Blender.app/Contents/MacOS/Blender` si no está en la ruta de comandos. Los siguientes ejemplos crean una segunda copia en la carpeta de trabajo. El original se conserva.

```sh
blender -b --factory-startup --python-exit-code 1 -P construir.py -- --salida .build/estudio.blend
blender -b .build/estudio.blend --python-exit-code 1 -P checks/validar_escena.py -P checks/validar_acceso.py -P visita.py
blender Sarria-1997.blend --python visita.py
```

Los controles comprueban que los recursos están empaquetados, que la cámara recorre los 576 fotogramas y que queda paso libre en la escalera y la pasarela. Se puede reproducir la galería y codificar el vídeo con las herramientas incluidas en Blender.

```sh
blender -b Sarria-1997.blend -P render.py -- --vistas 1,2,3,6,9,11,14,16,17 --ancho 2560 --muestras 24
blender -b Sarria-1997.blend -P render.py -- --vistas 21 --ancho 1110 --alto 924 --muestras 16
blender -b Sarria-1997.blend -P render.py -- --vistas 18,22,23 --ancho 5120 --alto 2560 --muestras 16 --jpg
python3 panoramas.py
blender -b Sarria-1997.blend -P render.py -- --animacion --ancho 1280 --muestras 8 --carpeta .build/fotogramas
blender -b --factory-startup --python-exit-code 1 -P montar.py
blender -b --factory-startup --python-exit-code 1 -P checks/validar_video.py
```

El render de animación reutiliza PNG existentes para poder reanudarse. Si cambias la escena, utiliza una carpeta vacía y proporciona la misma ruta a `montar.py -- --carpeta`. En Apple Silicon se solicita Metal cuando está disponible. La opción `--cpu` permite renderizar sin GPU.
