# Mahungu, site novo (protótipo)

Frente do novo site de notícias da Mahungu. É uma página única (`index.html`), sem dependências nem passo de build: abre-se no navegador ou serve-se com qualquer servidor estático.

    cd site-novo && python3 -m http.server 8000

## A ideia

O site não tem menu. No topo há uma frase, "Conta-me *tudo* *de todo o lado*", e as palavras a laranja são os filtros (tema, lugar e província). A página reorganiza-se com a resposta.

## Estado

- Notícias de 9 a 27 de Dezembro de 2026, escritas à mão dentro do `index.html` (constante `A`).
- Futebol: oito ligas, com resultados fixos (constante `LG`). Os emblemas dos clubes não estão incluídos; quando houver licença, basta preencher `EM` com o caminho de cada ficheiro.
- Letra dos títulos: Familjen Grotesk, a fazer de Paralucent até haver licença para web.

## Fotos

Este ramo só traz as fotos com licença livre. As restantes notícias mostram a arte da Mahungu no lugar da foto, até haver imagem licenciada.

| Ficheiro | Crédito |
|---|---|
| bazaruto.jpg | Tom Corser, CC BY-SA 3.0 |
| vila.jpg | Wikimedia Commons (confirmar autor e licença) |
| nigeria.jpg | Koutchika Lihouenou Gaspard, CC BY-SA 4.0 |
| mototaxi.jpg | Bram Berkelmans, CC BY-SA 4.0 |
| vingadores.jpg | Gage Skidmore, CC BY-SA 2.0 |
| professores.jpg, movitel.jpg | CC0 |

## Falta para ir para o ar

1. Ligar ao Mahungu Studio (este repositório), para as notícias virem da base de dados e cada uma ter o seu endereço.
2. Fotos licenciadas ou próprias para cada notícia.
3. Páginas de política de privacidade, sobre e contacto (necessárias para o AdSense).
4. Domínio e alojamento.
5. Confirmar no GABINFO se o site precisa de registo.
