# Estudio Infantil

Escribes una letra y sale el vídeo listo para YouTube: la canción cantada con voces infantiles, los personajes
animados y la letra en pantalla. Dura como mucho 3:30. Es gratis: todo se hace en tu ordenador, sin cuentas ni créditos.

## Abrirlo en Windows

1. Descarga el ZIP y descomprímelo (botón derecho, «Extraer todo»).
2. Doble clic en **Abrir Estudio Infantil**. Si Windows avisa de que no conoce el programa: «Más información» y
   «Ejecutar de todas formas».
3. La primera vez descarga unos 10 GB entre el programa y la IA musical. Después se abre en segundos.

Hace falta Windows 10 u 11 de 64 bits, 16 GB de memoria y 15 GB libres. No hace falta tarjeta gráfica.
En Mac o Linux, con [uv](https://docs.astral.sh/uv/) instalado: `./abrir.sh`.

## Usarlo

1. Pega una letra o elige un tema ya escrito. La regla de abajo enseña cuánto dura; si pasa de 3:30, avisa.
2. Escucha las versiones y elige una. Si ninguna convence, pide otra.
3. Pulsa «Hacer el vídeo» y descárgalo con la miniatura, el título, la descripción y las etiquetas.
4. Súbelo tú a YouTube y marca «contenido creado para niños». Repasa antes la canción: a veces la IA se come una palabra.

En un procesador de 4 núcleos, una canción de 2 minutos tarda unos 10 y su vídeo entre 1 y 3.

## Tus personajes

Si junto a la aplicación hay una carpeta `clips` con tus clips y un `clips.json`, los vídeos se montan con ellos,
cortados al compás y eligiendo el que va con cada verso. Si no la hay, salen animales dibujados.

```json
{"nombre": "Nombre del canal", "clips": [
  {"archivo": "bano/pompas.mp4", "temas": "burbuj espuma baño"},
  {"archivo": "casa/saludo.mp4", "temas": "hola familia", "comodin": true, "portada": true}
]}
```

`temas` son comienzos de palabra que piden ese clip; los `comodin` (al menos tres) valen para cualquier canción. Con
`"solo": "navidad nieve"`, el clip se usa únicamente en canciones que hablen de eso.
Los clips van en 16:9 y duran al menos 2,5 segundos. Esa carpeta no se sube al repositorio.

## Con qué está hecho

[ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5) (música y voces, MIT),
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) (sincroniza la letra, MIT) y FFmpeg.
Las licencias de los dibujos y la letra están en `estudio/recursos/LICENCIAS.md`.

Pruebas: `python -m unittest discover -s tests`.
