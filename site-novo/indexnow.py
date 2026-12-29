#!/usr/bin/env python3
"""Avisa o Bing e os outros motores do IndexNow das notícias novas.

    python3 site-novo/indexnow.py pasta-publicada

Corre depois do push para site-publicado. Envia a página inicial e as páginas
criadas no último commit; na primeira vez (chave nova) envia o sitemap todo.
"""
import json, re, subprocess, sys, time, urllib.request
from pathlib import Path

pub = Path(sys.argv[1])
chave = re.search(r"^INDEXNOW = '(\w+)'", (Path(__file__).parent / 'build.py').read_text(), re.M).group(1)
URL = 'https://mahungu.xyz'
novos = subprocess.run(['git', 'diff', '--name-only', '--diff-filter=A', 'HEAD~1', 'HEAD'], cwd=pub,
                       capture_output=True, text=True, check=True).stdout.split()
if f'{chave}.txt' in novos:
    urls = re.findall(r'<loc>(.*?)</loc>', (pub / 'sitemap.xml').read_text())
else:
    urls = [f"{URL}/{f[:-len('index.html')]}" for f in novos if re.fullmatch(r'n/\w+/index\.html', f)]
    if not urls:
        print('Sem notícias novas.')
        sys.exit()
    urls.insert(0, URL + '/')

# espera que o GitHub Pages sirva a última página nova e a chave
for alvo in (f'{URL}/{chave}.txt', urls[-1]):
    for _ in range(20):
        try:
            urllib.request.urlopen(alvo, timeout=20)
            break
        except OSError:
            time.sleep(30)
    else:
        sys.exit(f'{alvo} ainda não está no ar.')
corpo = json.dumps({'host': 'mahungu.xyz', 'key': chave, 'keyLocation': f'{URL}/{chave}.txt', 'urlList': urls}).encode()
pedido = urllib.request.Request('https://api.indexnow.org/indexnow', corpo, {'Content-Type': 'application/json; charset=utf-8'})
print(len(urls), 'endereços enviados, resposta', urllib.request.urlopen(pedido, timeout=30).status)
