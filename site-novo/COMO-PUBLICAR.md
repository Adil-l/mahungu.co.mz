# Como entra uma notícia no site

Tudo vive em `site-novo/index.html`, na constante `A` (uma linha por notícia) e na ordem `OR`.

## Campos de cada notícia

- `k`: chave curta, só letras minúsculas, única. Vira o endereço `/n/<k>/`.
- `o`: `mocambique`, `africa` ou `mundo`.
- `c`: `actualidade`, `cultura`, `desporto`, `tecnologia`, `economia` ou `ambiente`.
- `e`: etiqueta curta (província, país ou assunto).
- `d`, `m`, `y`: dia, mês e ano da notícia. Sem `m` e `y` conta como Dezembro de 2026.
- `l`: lista de províncias, com o nome como aparece no site (ex.: `["Gaza"]`), quando for de uma província.
- `t`: título. `r`: uma ou duas frases de resumo.
- `x`: lista de parágrafos (2 a 4).
- `h` e `u`: subtítulo e parágrafo de contexto, opcionais ("O que ainda não se sabe", por exemplo).
- `s`: fontes, `[["Nome","https://..."],["Nome sem ligação"]]`.

Depois de acrescentar a linha no topo de `A`, juntar a chave a `OR` (a ordem em que aparece na página inicial).

## Regras de redacção

- Texto sempre nosso, em português de Moçambique, curto e directo. Nunca copiar frases das fontes.
- Pelo menos uma fonte com ligação. Só factos que estão nas fontes; se as fontes não batem, dizer qual diz o quê.
- Nada de fotos de outros jornais ou agências. Foto só com licença livre, guardada em `img/<k>.jpg` e com crédito em `FOTOS` (no `build.py`) ou em `img/creditos.txt`.
- Não entram sem o sim do Adilson: acusações a uma pessoa pelo nome sem condenação, identificação de vítimas ou de menores, números que não batem entre fontes, e notícias com uma única fonte que seja rede social.

## Rascunhos e redacção

As notícias novas não entram directamente no `index.html`. Vão para `site-novo/rascunhos.json` (uma lista com os mesmos campos, mais `criado`, a data e hora em que foram escritas, e `av`, o motivo quando precisam do sim do Adilson).

O Adilson abre https://mahungu.xyz/redaccao/, carrega a foto de cada uma, escreve o crédito e publica. Publicar passa a notícia de `rascunhos.json` para `site-novo/noticias.json`, e o `build.py` junta o que está em `noticias.json` ao site. A foto fica em `img/<k>.jpg` e o crédito no campo `g`.

Um rascunho sem `av` que fique de uma corrida para a seguinte é publicado pela tarefa diária tal como está, com ou sem foto. Um rascunho com `av` nunca é publicado sem o Adilson.

## Publicar

```
python3 site-novo/build.py /tmp/dist   # confirma que constrói sem erro
git add -A site-novo && git commit -m "Notícias de <data>" && git push origin site-novo
```

O GitHub Actions (`.github/workflows/site.yml`) constrói e publica no ramo `site-publicado`, que é o que o mahungu.xyz serve.
