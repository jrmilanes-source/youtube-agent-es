# YouTube Agent (español)

Once skills para llevar un canal de YouTube: `yt-script`, `yt-package`, `yt-edit`, `yt-comment`,
`yt-plan`, `yt-viral`, `yt-retention`, `yt-shorts`, `yt-seo`, `yt-chapters` y `yt-audit`.

Es una adaptación de [youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill),
de Jake Schincariol (licencia MIT). Los cambios: el análisis de ganchos, títulos, muletillas y
capítulos entiende español además de inglés. Los patrones en español no están calibrados con vídeos
reales; sirven para comparar opciones entre sí.

Necesita Python 3, sin dependencias. No publica nada ni se conecta a internet desde sus scripts.
Para que escriba con tu voz, rellena `templates/voice.md` y guárdalo en `~/.claude/youtube/voice.md`.

## Instalación

```bash
git clone https://github.com/jrmilanes-source/youtube-agent-es.git
cp -r youtube-agent-es/skills/yt-* ~/.claude/skills/
```

## Estudio Infantil

En [`estudio-infantil/`](estudio-infantil/) hay una aplicación aparte: convierte una letra en una canción infantil
cantada y en su vídeo listo para subir. Se abre con doble clic en Windows y es gratuita.
