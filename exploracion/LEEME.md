# Sarrià 1997 · Visita a pie

Descomprime el paquete en una carpeta y abre **Explorar-Sarria.command** en macOS con Blender instalado. Conserva la carpeta exploracion y el archivo Sarria-1997.blend junto al lanzador.

Empiezas en la calle, mirando hacia Preferència. Mantén W para cruzar la puerta, subir los 18 escalones y llegar a la grada. Prueba **2** o **3**, pulsa **E** para sentarte y usa **C** para ver el campo desde los ojos del aficionado. Pulsa **E** de nuevo para volver al pasillo. En pasos estrechos la cámara se acerca al personaje y cambia temporalmente a primera persona si falta espacio.

## Retrato del aficionado

Pulsa **4** y después **O** para ver al aficionado en el campo. Para hacer el retrato desde la grada, pulsa **2**, **E** y **O**. Arrastra para girar alrededor del personaje y mueve la rueda para acercarte. Con **R** vuelves al encuadre inicial. Pulsa **P** para hacer una foto con el foco en la cara y **V** para verla cuando termine de calcularse.

La vista inicial usa colores simplificados para facilitar el movimiento. Con **M** puedes ver las texturas de la piel, el pelo y las prendas. Si la cámara tropieza con una pared, se acerca o vuelve a la vista de paseo hasta encontrar espacio. Pulsa **O** para recuperar tu vista anterior. Al caminar o cambiar de zona, abandonas el retrato.

El [origen del rostro y las referencias de la ropa](rostro/ORIGEN.md) se incluyen con la visita. Abre **Explorar-con-gorra.command** para jugar con la otra versión del aficionado.

## Controles

| Tecla | Función |
| --- | --- |
| W, A, S, D | Caminar. Mantén Mayús para correr. |
| Botón izquierdo y arrastrar | Mirar alrededor. La rueda ajusta la distancia en tercera persona. |
| Flechas, I, K | Caminar, girar y subir o bajar la mirada con el teclado. |
| C | Cambiar entre primera y tercera persona sin moverte del sitio. |
| O | Ver al aficionado de frente o volver al paseo. Permite girar a su alrededor de pie y sentado. |
| E | Sentarte en una butaca próxima o levantarte. Una vez sentado, puedes mirar alrededor y tomar fotos. |
| B | Activar o silenciar el sonido. Empieza silenciado. |
| P | Hacer una foto de la vista actual. Puedes seguir caminando mientras Blender la calcula en segundo plano. |
| V | Ver la última foto de esta sesión o volver a caminar. |
| R | Volver a orientar la mirada hacia el punto de referencia de la zona. |
| M | Alternar entre la vista sólida y la previsualización de materiales. La primera carga puede tardar. |
| H | Ampliar, ocultar o recuperar la ayuda. |
| Esc | Salir de la foto o terminar la visita y restaurar la vista de Blender. |

Las teclas **1 a 9** te llevan a la calle de Preferència, la pasarela, la grada baja, el centro del campo, Gol Sud, la tribuna cubierta, Gol Nord, los banquillos y la Avinguda de Sarrià, respectivamente. Algunos sectores están separados por vallas o por accesos sin modelar. Las colisiones alrededor de asientos y barandillas son aproximadas.

## Fotos y sonido

Las fotos se guardan como PNG en work/visita/Fotos dentro de la carpeta del lanzador. Usan la escena guardada, la pose del personaje y el encuadre del momento en que pulsas P. Las fotos se calculan con Cycles a 1920 píxeles de lado mayor. La vista en movimiento reduce la vegetación distante y simplifica la iluminación. La visita no guarda cambios en la maqueta.

El sonido cambia gradualmente al entrar en Preferència. La ropa roza al moverte y la butaca suena al sentarte y levantarte. Las pisadas se detienen al sentarte y el sonido se pausa al ver una foto. El audio mezcla tráfico, aire y golondrinas con pasos que cambian según el suelo. Es una recreación sonora. Los fragmentos proceden de las tomas CC0 de Joseph Sardin en BigSoundBank que ya usa el proyecto, [0606](https://bigsoundbank.com/step-shoe-on-stone-staircase-s0606.html), [0123](https://bigsoundbank.com/under-a-highway-bridge-s0123.html) y [3574](https://bigsoundbank.com/barn-swallows-in-the-city-3-s3574.html). Los efectos de hierba, escalera, tejido y butaca se han sintetizado para la visita.

Para repetir la visita en la misma sesión de Blender usa F3 y busca «Explorar Sarrià a pie».
