# Estudio Infantil: diseño

## Qué y por qué

Una aplicación para una persona no técnica con Windows: mete una letra y saca el vídeo de una canción infantil listo para
subir a YouTube, cantado con voces de niños. Máximo 3:30. Tiene que ser gratuita, también por canción.

No hace: subir a YouTube, cuentas, edición de vídeo.

## Enfoques

- **IA musical en el propio PC (elegido).** Gratis sin límite y sin cuentas. A cambio descarga unos 10 GB y tarda más.
- Servicios en la nube (ElevenLabs, Suno). Mejor voz, pero cuestan dinero o no permiten uso comercial gratis.
- Voz hablada sobre base musical. Ligera, pero no canta.

## Recorrido

Letra o tema ya escrito → la página estima la duración y avisa si pasa de 3:30 (nunca corta) → varias versiones para
escuchar, con aviso de si se entiende → vídeo 1080p con karaoke, miniatura, título, descripción y etiquetas.

## Piezas (`estudio-infantil/estudio/`)

| Fichero | Hace |
|---|---|
| `letra.py` | Divide en estrofas y estribillo, estima la duración, guarda los temas ya escritos |
| `musica.py` | Canta con ACE-Step 1.5 turbo |
| `sincronia.py` | Escucha la canción y pone tiempo a cada palabra; puntúa si se entiende |
| `clips.py` | Vídeo con los clips de los personajes, cortados al compás y elegidos por la letra |
| `dibujo.py`, `video.py` | Vídeo con animales dibujados cuando no hay clips; miniaturas |
| `textos.py` | Textos para YouTube |
| `motor.py` | Descarga la IA la primera vez y continúa si se corta |
| `taller.py` | Proyectos en disco y cola: un trabajo pesado a la vez, en procesos aparte |
| `__main__.py`, `web/` | Servidor solo local y la página |

## Decisiones

- Cada paso pesado va en su proceso: la memoria vuelve entera al sistema (objetivo: PC de 16 GB sin tarjeta gráfica).
- El servidor solo escucha en 127.0.0.1 y rechaza peticiones de otras webs.
- Los clips y las canciones de los personajes no se guardan en este repositorio, que es público.
- El programa y los modelos van en `%LOCALAPPDATA%\EstudioInfantil`: borrar esa carpeta lo desinstala.
