# Vídeos das notícias

Vídeo vertical (1080×1920) feito a partir de uma história em `historias/<chave>.json`.
Precisa de Node com Playwright, Python com numpy e FFmpeg. As fotos são as de `site-novo/img` (ramo `site-novo`).

```bash
# ver imagens paradas primeiro
node video/render.mjs video/historias/viajantes.json --fotos <img> --quadros 0,2.5,10.5 --saida quadros
# som e vídeo
python3 video/som.py video/historias/viajantes.json som0.wav
ffmpeg -i som0.wav -af loudnorm=I=-14:TP=-1.5 -ar 48000 -ac 2 som.wav
node video/render.mjs video/historias/viajantes.json --fotos <img> --som som.wav --saida reel.mp4
# pôr na agenda (hora de Maputo)
php artisan mahungu:agendar-video video/historias/viajantes.json reel.mp4 --em="2026-12-30 18:00" --utilizador=<email>
```

`SOCIAL_SIMULATE=true` percorre a agenda sem publicar nada. O vídeo sai só no Instagram e no Facebook.
O crédito das fotos vai sempre no último quadro e na legenda.
