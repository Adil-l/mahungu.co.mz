# Site da Mahungu

Fontes do site público (mahungu.xyz). O Mahungu Studio (Laravel) continua na raiz do repositório.

- `index.html`: modelo da página inicial e as notícias (constante `A`).
- `img/`: só fotos com direitos confirmados. Notícia sem foto aqui sai sem foto.
- `paginas/`: Sobre, Contacto, Privacidade, Termos e 404.
- `build.py`: gera o site estático (página inicial, `/n/<chave>/` por notícia, sitemap com marcas de notícia, `rss.xml`, `llms.txt`, robots, CNAME).
- `indexnow.py`: depois de publicar, avisa o Bing e outros motores das notícias novas.

```
python3 site-novo/build.py pasta-de-saida
```

O resultado vai para o ramo `site-publicado`, que é o que o GitHub Pages serve.

## Por fazer

- Confirmar no GABINFO se o site precisa de registo (Lei 19/2026).
- Ligar o site ao Studio para as notícias entrarem sem editar o `index.html` à mão.
- Emblemas dos clubes só com licença (`EM` no `index.html`).
