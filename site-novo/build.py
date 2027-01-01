#!/usr/bin/env python3
"""Constrói o site estático da Mahungu a partir de index.html (modelo + notícias).

    python3 site-novo/build.py [pasta-de-saida]

Sai: página inicial, uma página por notícia em /n/<chave>/, sobre, contacto,
privacidade, termos, 404, sitemap.xml (com as marcas do Google News), rss.xml,
llms.txt, robots.txt, a chave do IndexNow, CNAME e .nojekyll.
Só entram fotos que estão em img/ (com direitos confirmados, ver FOTOS).
"""
import datetime, json, re, shutil, subprocess, sys, html, urllib.parse
from pathlib import Path
from PIL import Image, ImageOps

AQUI = Path(__file__).parent
SAI = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / 'dist'
DOM = 'mahungu.xyz'
BING = '4CB185ADB32DA30CDC0114A99E6BD5AC'  # verificação do Bing Webmaster Tools (não tirar)
ADS = 'ca-pub-1584904220097610'  # Google AdSense
CWA = 'b52ed775b4c24acaa998ceadd246a45d'  # Cloudflare Web Analytics (token público)
URL = 'https://' + DOM
INDEXNOW = 'dfb58980dcbdfa82f77d1fb4bb59939b'  # chave pública do IndexNow (o indexnow.py lê-a daqui)
ANO = 2026
KIT = '10400556'  # formulário da newsletter no Kit (número público)
MESES = 'Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro'.split()

C = 'https://commons.wikimedia.org/wiki/File:'
# chave: (crédito, página de origem)
FOTOS = {
    'bazaruto': ('Tom Corser, CC BY-SA 3.0', ''),
    'vila': ('Wikimedia Commons', ''),
    'nigeria': ('Koutchika Lihouenou Gaspard, CC BY-SA 4.0 (arquivo)', ''),
    'mototaxi': ('Bram Berkelmans, CC BY-SA 4.0', ''),
    'professores': ('Imagem ilustrativa, CC0', ''),
    'movitel': ('Imagem ilustrativa, CC0', ''),
    'libano': ('Vyacheslav Argenberg, CC BY 4.0 (arquivo)', C + 'Beirut_skyline,_Beirut,_Lebanon.jpg'),
    'cabo': ('Graeme Churchard, CC BY 2.0 (arquivo)', C + '2009-November-30-Langa_Township.jpg'),
    'bolivia': ('mark goble, CC BY 2.0 (arquivo)', C + 'Sorata,_Bolivia.jpg'),
    'eastwood': ('Thomas Wolf, www.foto-tw.de, CC BY-SA 3.0', C + 'Hollywood_Sign_(Zuschnitt).jpg'),
    'xbox': ('Der. Bellemer, CC BY-SA 4.0', C + 'Xbox_Series_X_2.jpg'),
    'sacur': ('Stacey, Brian, CC BY-SA 4.0 (arquivo)', C + 'Carnival_Parade_in_Rio_-_Sambadrome_Monday_Night_13.jpg'),
    'hcm': ('Jcornelius, CC BY-SA 4.0', C + 'Central_Hospital_Maputo,_July_2018_(1).jpg'),
    'avenida': ('Claus Wonnemann, CC BY-SA 4.0', C + 'Avenida_25_de_Setembro_in_Maputo_with_Teatro_Avenida_building.jpg'),
    'fronteira': ('Raul Soler, CC BY-SA 2.0 (arquivo)', C + 'Ressano_Garcia_(8663793684).jpg'),
    'kinshasa': ('EdwinAlden.1995, CC BY-SA 4.0 (arquivo)', C + 'Kinshasa_city_from_above,_2020_leveled.jpg'),
    'onu': ('Jakub Hałun, CC BY 4.0', C + 'Shore_of_the_East_River_with_Headquarters_of_the_United_Nations,_New_York_City,_20231005_1131_2226.jpg'),
    'bebidas': ('PattayaPatrol, CC BY-SA 4.0 (imagem ilustrativa)', C + 'DFC_0603_Bottles_of_liquor_lined_up_on_a_backlit_bar_shelf_glowing_in_cool_blue_light.jpg'),
    'cinema': ('Jcornelius, CC BY-SA 3.0 (arquivo)', C + 'Cinema_Scala_Maputo.jpg'),
    'mandlakazi': ('Erik Cleves Kristensen, CC BY 2.0 (arquivo)', C + 'EN1_close_to_Xai-Xai_(2488716927).jpg'),
    'amazonia': ('NASA, MODIS Land Rapid Response Team, domínio público (arquivo)', C + 'Record-setting_Drought_in_Brazil_(MODIS).jpg'),
    'droga': ('Ana Raquel S. Hernandes, CC BY-SA 2.0 (arquivo)', C + 'Conselho_Municipal_de_Inhambane_(8358204002).jpg'),
    'artes': ('Gustavo Sugahara, CC BY 2.0 (arquivo)', C + 'The_Independence_Square_(7667683818).jpg'),
    'lam': ('Pedro Aragão, CC BY-SA 3.0 (arquivo, 1993)', C + 'LAM_Mozambique_Airlines_Boeing_767-200ER_EI-CEM_FAO_1993.png'),
    'chips': ('Radiotrefoil, CC BY-SA 4.0 (imagem ilustrativa)', C + 'Multicrystalline_silicon_wafer_with_thin_film_iridescence.jpg'),
    'muidumbe': ('A Verdade, CC BY 2.0 (município de Mueda, distrito vizinho, arquivo de 2013)', C + 'Municipio_de_Mueda_2_(9806379953)_(2).jpg'),
    'tiktok': ('Andersen Pecorone, CC BY 2.0 (sede da Comissão Europeia, arquivo de 2015)', C + 'Berlaymont_building_2015.jpg'),
    'tempestade': ('Nicholas Hartmann, CC BY-SA 4.0 (aeroporto de Milwaukee, arquivo de 2008)', C + '2008_aircraft_deicing_at_gate.jpg'),
    'carne': ('Julia Grahl, CC BY-SA 4.0 (Moçambique, arquivo de 2017; recortada)', C + 'Cattle_between_cars_in_the_middle_of_a_dirt_road.jpg'),
    'vingadores': ('Gage Skidmore, CC BY-SA 2.0 (Joe Russo, arquivo de 2019)', C + 'Joe_Russo_(48385341031).jpg'),
    'ebola': ('MONUSCO, CC BY-SA 2.0 (António Guterres em Mangina, RD Congo, arquivo de 2019)', C + 'SECRETARY-GENERAL’S_VISIT_TO_THE_DEMOCRATIC_REPUBLIC_OF_THE_CONGO_(48710359796).jpg'),
    'massingir': ('Mussivane84, CC BY-SA 4.0 (Massingir, arquivo de 2017)', C + 'Barragem_massingir.jpg'),
    'kiev': ('Sergey Galyonkin, CC BY-SA 2.0 (Kiev, arquivo de 2015)', C + 'Kyiv_skyline_(15688086793).jpg'),
    'maradona': ('Fernando Martello, CC BY-SA 4.0 (mural na Grande Buenos Aires, arquivo de 2021)', C + 'Mural_maradona_en_munro.jpg'),
    'nacala': ('Tadeu Paiva, CC BY-SA 4.0 (Nacala, arquivo de 2014)', C + 'Nacala_Porto.jpg'),
    'chapo': ('VOA, domínio público (Daniel Chapo, então governador de Inhambane, arquivo de 2016)', C + 'Daniel_Chapo_2016.jpg'),
    'cuna': ('Themisterpaps, CC BY 4.0 (Estádio do Zimpeto, arquivo de 2023)', C + 'Estádio_Nacional_do_Zimpeto.jpg'),
    'altman': ('Coolcaesar, CC BY 4.0 (sede da OpenAI em São Francisco, arquivo de 2025)', C + '1515_Third_Street.jpg'),
    'radja': ('Marten Kuilman, CC BY 2.0 (edifício da Rádio Moçambique, arquivo de 2012)', C + 'Radio_Mocambique_building_in_Maputo_2.jpg'),
}
VIDEOS = {'niassa': ('ncbTqTUxIdo', 'STV Notícias'), 'barragem': ('qrksmor3VK0', 'Televisão de Moçambique')}
TE = {'': 'tudo', 'actualidade': 'a actualidade', 'cultura': 'a cultura', 'desporto': 'o desporto',
      'tecnologia': 'a tecnologia', 'economia': 'a economia', 'ambiente': 'o ambiente'}
LU = {'mocambique': 'de Moçambique', 'africa': 'de África', 'mundo': 'do mundo'}

T = (AQUI / 'index.html').read_text()
# notícias publicadas pela página de redacção (noticias.json): entram no topo de A e de OR
NOVAS = json.loads((AQUI / 'noticias.json').read_text() or '[]') if (AQUI / 'noticias.json').exists() else []
if NOVAS:
    NOVAS.sort(key=lambda n: (n.get('y', 2026), n.get('m', 12), n['d']), reverse=True)
    limpa = lambda n: {k: v for k, v in n.items() if k not in ('f', 'av', 'criado', 'gu')}
    assert T.count('const A=[\n') == 1 and T.count("const OR='") == 1
    T = T.replace('const A=[\n', 'const A=[\n' + ',\n'.join(json.dumps(limpa(n), ensure_ascii=False, separators=(',', ':')) for n in NOVAS) + ',\n')
    T = T.replace("const OR='", "const OR='" + ' '.join(n['k'] for n in NOVAS) + ' ')
FOTOS = {k: v for k, v in FOTOS.items() if (AQUI / 'img' / f'{k}.jpg').exists()}
# fotos postas à mão em img/ (chave.jpg); crédito em img/creditos.txt, uma linha "chave: crédito"
CRED = {}
if (AQUI / 'img' / 'creditos.txt').exists():
    for linha in (AQUI / 'img' / 'creditos.txt').read_text().splitlines():
        if ':' in linha and not linha.lstrip().startswith('#'):
            c, v = linha.split(':', 1)
            CRED[c.strip()] = v.strip()
CRED.update({n['k']: n['g'] for n in NOVAS if n.get('g')})
ORIG = {n['k']: n['gu'] for n in NOVAS if n.get('gu')}  # página de origem da foto
for f in sorted((AQUI / 'img').glob('*.jpg')):
    if f.stem in CRED:
        FOTOS[f.stem] = (CRED[f.stem], ORIG.get(f.stem, ''))
    elif f.stem not in FOTOS:
        FOTOS[f.stem] = ('Direitos reservados', '')


def troca(s, a, b, n=1):
    assert s.count(a) == n, (a[:60], s.count(a))
    return s.replace(a, b)


# ---------- dados ----------
i, j = T.index('const A=['), T.index("document.addEventListener('error'")
pre = re.search(r"mi='[^']*',rm='[^']*',de='[^']*'", T).group(0)
A = json.loads(subprocess.run(['node', '-'], input=f"const {pre};{T[i:j]};console.log(JSON.stringify(A))",
                              capture_output=True, text=True, check=True).stdout)
OR = re.search(r"const OR='([^']*)'", T).group(1).split()
PO = dict(re.findall(r"(\w+):'(\d+% \d+%)'", re.search(r"PO=\{[^}]*\}", T).group(0)))
PO.pop('onu', None)
B = {a['k']: a for a in A}
for a in A:
    a['foto'] = a['k'] in FOTOS
    if a['foto']:
        a['g'] = FOTOS[a['k']][0]
for a in A:
    a.setdefault('m', 12)
    a.setdefault('y', 2026)
    a['iso'] = f"{a['y']}-{a['m']:02d}-{a['d']:02d}"
    a['curta'] = f"{a['d']} {MESES[a['m'] - 1][:3]}"
    a['longa'] = f"{a['d']} de {MESES[a['m'] - 1]} de {a['y']}"
LST = [B[k] for k in OR]
assert len(LST) == len(A)

# ---------- peças comuns ----------
ESTILOS = ''.join(re.findall(r'<style>.*?</style>', T, re.S))
LOGO = re.search(r'<svg viewBox="0 0 1000 436">.*?</svg>', T, re.S).group(0)
FONTES = re.search(r'<link rel="preconnect".*?display=swap">', T, re.S).group(0)
EXTRA = '''<style>
#ft{display:block;padding-block:80px 32px;font-size:16px}#ft .gr{align-items:start}.fx{grid-column:span 6;color:#fff;font-family:var(--tt);font-weight:600;letter-spacing:-.02em}#ft nav{grid-column:span 2;display:grid;gap:12px;align-content:start}#ft h2{font:600 14px/1.4 Inter,sans-serif;letter-spacing:0;color:#a9a3d6;margin-bottom:4px}#ft a{color:#fff;font-weight:500;text-decoration:none}#ft a:hover{color:#ff7d58}#ft p{max-width:none}
.fb{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px 32px;margin-top:80px;padding-top:24px;border-top:1px solid #2c2760;color:#a9a3d6;font-size:14px}
.pg{padding-block:64px 96px}.pg .tx2{grid-column:3/span 8}.pg h1{grid-column:3/span 8}.pg .tx2 a,.vd a{color:var(--ink);font-weight:600;text-decoration:underline;text-decoration-color:var(--lj);text-underline-offset:3px}.pg li{font-size:19px;line-height:1.62;margin:0 0 .5em 1.2em;list-style:disc;max-width:62ch}
#mf a.p{color:#ff7d58}#mf a.p:hover{color:#fff}.vd{grid-column:1/-1}.vd iframe{display:block;width:100%;aspect-ratio:16/9;border:0;background:#000}
#nl{background:var(--lj);color:#030036;padding-block:80px}#nl .gr{align-items:end}.nx{grid-column:span 7}.nx p{font-size:20px;line-height:1.45;margin-top:24px;max-width:34ch}
.nf{grid-column:8/-1;font-size:16px}.nf label{display:block;font-weight:600;margin-bottom:8px}.nf div{display:flex}.nf input{flex:1;height:56px;padding:0 16px;font:inherit;font-size:17px;color:#030036;background:#fff;border:2px solid #030036;border-right:0;border-radius:0}.nf button{height:56px;padding:0 22px;font-weight:600;background:#030036;color:#fff;white-space:nowrap}.nf button:hover{background:#1b1660}.nf button:disabled{opacity:.6}.nf p{margin-top:12px;font-size:14px;line-height:1.4}.nf p.ok{font:600 var(--t2)/1.2 var(--tt);margin:0}.nf a{text-decoration:underline;text-underline-offset:3px}#nl :focus-visible{outline-color:#030036;outline-offset:4px}
.pg .nf{max-width:560px;margin:32px 0 48px}.pg .nf input{border-color:var(--ink)}.pg .nf button{background:var(--lj);color:#030036}
@media(max-width:1000px){.nx,.nf{grid-column:1/-1}}@media(max-width:480px){#nl{padding-block:56px}.nf button{text-align:center}.nf div{flex-direction:column;gap:12px}.nf input{flex:none;border-right:2px solid}}
@media(max-width:1000px){.fx{grid-column:1/-1}#ft nav{grid-column:span 4}}
@media(max-width:760px){.pg{padding-block:88px 56px}.pg .tx2,.pg h1{grid-column:1/-1}#ft{padding-block:56px 24px}#ft nav{grid-column:span 6}.fb{margin-top:56px}}
</style>'''
PE = f'''<footer class="w" id="ft"><div class="gr"><p class="t0 fx">Conta-me tudo,<br>de todo o lado.</p>
<nav aria-label="Temas"><h2>Temas</h2><a href="/#ver-actualidade">Actualidade</a><a href="/#ver-cultura">Cultura</a><a href="/#ver-desporto">Desporto</a><a href="/#ver-tecnologia">Tecnologia</a><a href="/#ver-economia">Economia</a><a href="/#ver-ambiente">Ambiente</a></nav>
<nav aria-label="Lugares"><h2>Lugares</h2><a href="/#ver-tudo-em-mocambique">Moçambique</a><a href="/#ver-tudo-em-africa">África</a><a href="/#ver-tudo-em-mundo">Mundo</a></nav>
<nav aria-label="Mahungu"><h2>Mahungu</h2><a href="/sobre/">Sobre</a><a href="/newsletter/">Newsletter</a><a href="/contacto/">Contacto</a><a href="/privacidade/">Privacidade</a><a href="/termos/">Termos</a><a href="https://www.instagram.com/mahungu_mz/" target="_blank" rel="noopener">Instagram</a><a href="https://www.facebook.com/profile.php?id=61589477546392" target="_blank" rel="noopener">Facebook</a></nav></div>
<div class="fb"><svg viewBox="0 0 1000 436" aria-hidden="true">{LOGO.split('>', 1)[1]}<p>© {ANO} Mahungu. Textos nossos, com as fontes à vista.</p></div></footer>'''
FORM = f'''<form class="nf" action="https://app.kit.com/forms/{KIT}/subscriptions" method="post"><label for="nm">O teu email</label><div><input id="nm" type="email" name="email_address" autocomplete="email" placeholder="nome@exemplo.com" required><button>Quero receber</button></div><p role="status">Grátis. Sais quando quiseres, com um clique. <a href="/privacidade/">Privacidade</a></p></form>
<script>document.querySelector('.nf').onsubmit=async e=>{{e.preventDefault();const f=e.target,b=f.querySelector('button'),s=f.querySelector('[role=status]');b.disabled=true;s.textContent='A enviar…';let r;try{{r=await fetch(f.action,{{method:'POST',body:new FormData(f),headers:{{Accept:'application/json'}}}})}}catch(x){{f.submit();return}}let j={{}};try{{j=await r.json()}}catch(x){{}}b.disabled=false;if(r.ok&&j.status!=='failed'){{f.querySelector('div').hidden=f.querySelector('label').hidden=true;s.className='ok';s.textContent='Falta um passo: abre o teu email e confirma a subscrição.'}}else s.textContent='Não deu para inscrever. Confere o email e tenta outra vez.'}};if(new URLSearchParams(location.search).has('confirmado')){{const f=document.querySelector('.nf'),s=f.querySelector('[role=status]');f.querySelector('div').hidden=f.querySelector('label').hidden=true;s.className='ok';s.textContent='Subscrição confirmada. Até domingo.'}}</script>'''
NL = f'''<section class="w" id="nl" aria-labelledby="nt"><div class="gr"><div class="nx"><h2 class="t0" id="nt">Conta-me a semana.</h2><p>Um email ao domingo com o que se passou em Moçambique, em África e no mundo.</p></div>{FORM}</div></section>'''
ERRO = "<script>document.addEventListener('error',e=>{const i=e.target;if(i.tagName!=='IMG')return;const f=i.closest('figure');if(f)f.remove();else i.remove()},true)</script>"
esc = html.escape
ORG = {'@type': 'Organization', 'name': 'Mahungu', 'url': URL, 'logo': f'{URL}/og.png', 'sameAs': ['https://www.instagram.com/mahungu_mz/', 'https://www.facebook.com/profile.php?id=61589477546392']}
DESC = 'Conta-me tudo, de todo o lado. Notícias de Moçambique, de África e do mundo, escritas pela Mahungu a partir de várias fontes, com as fontes à vista.'


def cabeca(titulo, desc, caminho, img='', tipo='website', extra=''):
    og = f'{URL}/img/{img}.jpg' if img else f'{URL}/og.png'
    return f'''<!DOCTYPE html>
<html lang="pt-MZ"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{URL}{caminho}">
<meta property="og:site_name" content="Mahungu"><meta property="og:type" content="{tipo}"><meta property="og:title" content="{esc(titulo)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{URL}{caminho}"><meta property="og:image" content="{og}"><meta property="og:locale" content="pt_MZ"><meta name="twitter:card" content="summary_large_image">
<meta name="robots" content="max-image-preview:large"><link rel="alternate" type="application/rss+xml" title="Mahungu" href="/rss.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><meta name="theme-color" content="#030036">
{FONTES}
<meta name="google-adsense-account" content="{ADS}"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADS}" crossorigin="anonymous"></script>
<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "{CWA}"}}'></script>
{extra}'''


def topo(frase):
    return f'''<header class="w dn" id="h"><a id="lg" href="/" aria-label="Mahungu, página inicial">{LOGO}</a>
<div id="mf">{frase}</div>
<a id="lb" href="/#procurar" aria-label="Procurar"><svg width="20" height="20"><circle cx="8.5" cy="8.5" r="6"/><path d="m13 13 5 5"/></svg><span>Procurar</span></a></header>'''


def lista(L):
    out = []
    for a in L:
        mi = f'<img class="mi" src="/img/{a["k"]}.jpg" alt="" loading="lazy">' if a['foto'] else ''
        out.append(f'<li><a href="/n/{a["k"]}/"><p class="c">{a["e"]}</p><h3 class="t2">{a["t"]}</h3><p class="d">{a["curta"]}</p>{mi}</a></li>')
    return ''.join(out)


def escreve(caminho, texto):
    f = SAI / caminho
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(texto)


# ---------- saída ----------
if SAI.exists():
    for x in SAI.iterdir():
        if x.name != '.git':
            shutil.rmtree(x) if x.is_dir() else x.unlink()
SAI.mkdir(parents=True, exist_ok=True)
(SAI / 'img').mkdir(exist_ok=True)
for k in list(FOTOS):
    shutil.copy(AQUI / 'img' / f'{k}.jpg', SAI / 'img' / f'{k}.jpg')
# capas da newsletter: todas em 4:3, porque os programas de email não sabem recortar
(SAI / 'email').mkdir(exist_ok=True)
for k in FOTOS:
    x, y = (int(v) / 100 for v in re.findall(r'\d+', PO.get(k, '50% 45%')))
    ImageOps.fit(Image.open(AQUI / 'img' / f'{k}.jpg').convert('RGB'), (840, 630), Image.LANCZOS, centering=(x, y)).save(SAI / 'email' / f'{k}.jpg', quality=72, optimize=True)

# ---------- página inicial ----------
H = T
H = re.sub(r'<!DOCTYPE html>.*?display=swap">\n',
           lambda m: cabeca('Mahungu: notícias de Moçambique, de África e do mundo',
                            DESC, '/', extra=f'<meta name="msvalidate.01" content="{BING}">' + '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Mahungu', 'url': URL + '/', 'inLanguage': 'pt-MZ', 'publisher': ORG}, ensure_ascii=False) + '</script>'),
           H, count=1, flags=re.S)
H = troca(H, 'src="${a.k}.jpg"', 'src="/img/${a.k}.jpg"', 3)
H = troca(H, 'href="#${a.k}"', 'href="/n/${a.k}/"', 2)
H = troca(H, 'href="#${f.k}"', 'href="/n/${f.k}/"')
H = troca(H, "const s=l.dataset.f+'.jpg'", "const s='/img/'+l.dataset.f+'.jpg'")
H = troca(H, "const B=Object.fromEntries", f"const FT=new Set({json.dumps(sorted(FOTOS))}),GC={json.dumps({k: v[0] for k, v in FOTOS.items()}, ensure_ascii=False)};A.forEach(a=>{{if(FT.has(a.k))a.g=GC[a.k];else a.i=0}});\nconst B=Object.fromEntries")
H = troca(H, "const F={c:'',l:'',q:'',n:0}", "A.forEach(a=>a.i===0?SO.add(a.k):SO.delete(a.k));\nconst F={c:'',l:'',q:'',n:0}")
# endereços antigos (#chave) seguem para a página da notícia
H = troca(H, "$('home').hidden=!!a;$('ar').hidden=!a;if(a){artigo(a);scrollTo(0,0)}",
          "if(a){location.replace('/n/'+h+'/');return}$('home').hidden=false;$('ar').hidden=true;if(0){}")
H = troca(H, "vai();\n}</script>", "vai();if(location.hash==='#procurar'){history.replaceState(null,'',location.pathname);$('lb').click()}\n}</script>")
# a lista vai também no HTML, para motores de busca e assistentes que não correm JavaScript;
# o JavaScript esvazia-a e monta a página normal
H = troca(H, 'id="re"></div>', f'id="re"><ol class="li">{lista(LST)}</ol></div>')
H = troca(H, "vai();if(location.hash==='#procurar')", "$('re').innerHTML='';vai();if(location.hash==='#procurar')")
H = re.sub(r'<footer class="w" id="ft">.*?</footer>', lambda m: EXTRA + NL + PE, H, count=1, flags=re.S)
escreve('index.html', H)

# ---------- notícias ----------
for a in A:
    k = a['k']
    outros = sorted([b for b in LST if b is not a], key=lambda b: (-((b['c'] == a['c']) + (b['o'] == a['o'])), -int(b['iso'].replace('-', ''))))[:4]
    resumo = f"{a['t']}\n\n{a['r']}\n\n{URL}/n/{k}/"
    pq = k in ('ferroviario', 'volei', 'lam', 'eastwood')
    fig = ''
    if a['foto']:
        fig = f'<figure{" class=pq" if pq else ""}><img src="/img/{k}.jpg" alt="" style="object-position:{PO.get(k, "50% 45%")}"><figcaption class="d">Foto: {esc(a["g"])}</figcaption></figure>'
    elif k in VIDEOS:
        v, quem = VIDEOS[k]
        fig = f'<figure class="vd"><iframe src="https://www.youtube-nocookie.com/embed/{v}" title="Vídeo: {esc(quem)}" loading="lazy" allow="encrypted-media; picture-in-picture" allowfullscreen></iframe><figcaption class="d">Vídeo: {esc(quem)}, no YouTube</figcaption></figure>'
    fontes = ', '.join(f'<a href="{esc(s[1])}" target="_blank" rel="noopener">{s[0]}</a>' if len(s) > 1 and s[1] else s[0] for s in a['s'])
    ctx = f'<h2 class="t1">{a["h"]}</h2><p>{a["u"]}</p>' if a.get('h') else ''
    data = a['iso']
    ld = {'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': a['t'], 'description': a['r'],
          'datePublished': data, 'inLanguage': 'pt-MZ', 'mainEntityOfPage': f'{URL}/n/{k}/',
          'author': {'@type': 'Organization', 'name': 'Mahungu', 'url': URL},
          'publisher': ORG}
    if a['foto']:
        ld['image'] = f'{URL}/img/{k}.jpg'
    frase = f'<span class="ini">Conta-me </span><a class="p" href="/#ver-{a["c"]}">{TE[a["c"]]}</a> <a class="p" href="/#ver-tudo-em-{a["o"]}">{LU[a["o"]]}</a>'
    escreve(f'n/{k}/index.html', cabeca(a['t'] + ' | Mahungu', a['r'], f'/n/{k}/', k if a['foto'] else '', 'article',
            f'<meta property="article:published_time" content="{data}"><script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>') + ESTILOS + EXTRA + f'''</head><body>
{topo(frase)}
<main class="w" id="ar"><article class="gr"><div class="at"><p class="c">{a["e"]}</p><h1 class="t0">{a["t"]}</h1><p class="ld">{a["r"]}</p></div>{fig}<div class="me"><p class="d">Mahungu, <time datetime="{data}">{a["longa"]}</time></p><div class="sh"><a class="bt" href="https://wa.me/?text={urllib.parse.quote(resumo)}" target="_blank" rel="noopener">Contar no WhatsApp</a><button class="bt o" id="cp" data-t="{esc(resumo)}">Copiar resumo</button></div></div>
<div class="tx2">{''.join(f'<p>{p}</p>' for p in a['x'])}{ctx}<p class="fo">Fontes: {fontes}</p></div><div class="li"><h2 class="t1">Conta-me mais</h2><ol>{lista(outros)}</ol></div></article></main>
{NL}{PE}
{ERRO}<script>document.getElementById('cp').onclick=async e=>{{try{{await navigator.clipboard.writeText(e.target.dataset.t);e.target.textContent='Copiado'}}catch(x){{e.target.textContent='Não deu para copiar'}}}}</script></body></html>''')

# ---------- páginas fixas ----------
for f in sorted((AQUI / 'paginas').glob('*.html')):
    corpo = f.read_text()
    tit, desc = re.search(r'<!--\s*(.*?)\s*\|\s*(.*?)\s*-->', corpo).groups()
    corpo = corpo.split('-->', 1)[1].strip()
    if f.stem == 'sobre':
        cred = ''.join(f'<li>{B[k]["t"]}: {(f"<a href={chr(34)}{esc(u)}{chr(34)} target=_blank rel=noopener>{esc(g)}</a>" if u else esc(g))}</li>' for k, (g, u) in FOTOS.items() if k in B)
        corpo = corpo.replace('<!--CREDITOS-->', f'<ul>{cred}</ul>')
    corpo = corpo.replace('<!--NEWSLETTER-->', FORM)
    frase = '<span class="ini">Conta-me </span><a class="p" href="/">tudo</a> <a class="p" href="/">de todo o lado</a>'
    pagina = cabeca(tit + ' | Mahungu', desc, f'/{f.stem}/' if f.stem != '404' else '/404.html') + ESTILOS + EXTRA + f'''</head><body>
{topo(frase)}
<main class="w pg" id="ar"><div class="gr"><h1 class="t0">{tit}</h1><div class="tx2">{corpo}</div></div></main>
{PE}</body></html>'''
    escreve('404.html' if f.stem == '404' else f'{f.stem}/index.html', pagina)

# ---------- ficheiros de serviço ----------
fixas = [f.stem for f in (AQUI / 'paginas').glob('*.html') if f.stem != '404']
urls = [('/', max(a['iso'] for a in A), None)] + [(f'/n/{a["k"]}/', a['iso'], a) for a in LST] + [(f'/{p}/', '', None) for p in sorted(fixas)]
# o Google só aceita marcas de notícia em artigos dos últimos dois dias
LIMITE = (datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).date() - datetime.timedelta(days=2)).isoformat()


def url_mapa(u, d, a):
    n = f'<news:news><news:publication><news:name>Mahungu</news:name><news:language>pt</news:language></news:publication><news:publication_date>{d}</news:publication_date><news:title>{esc(html.unescape(a["t"]))}</news:title></news:news>' if a and d >= LIMITE else ''
    return f'<url><loc>{URL}{u}</loc>{f"<lastmod>{d}</lastmod>" if d else ""}{n}</url>\n'


escreve('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n' +
        ''.join(url_mapa(*x) for x in urls) + '</urlset>\n')
# cópia com outro nome: o Search Console ficou preso num erro antigo do sitemap.xml
shutil.copy(SAI / 'sitemap.xml', SAI / 'mapa-noticias.xml')
RECENTES = sorted(LST, key=lambda a: a['iso'], reverse=True)


def item(a):
    data = datetime.datetime.fromisoformat(a['iso'] + 'T00:00:00+02:00').strftime('%a, %d %b %Y %H:%M:%S %z')
    return f'<item><title>{esc(html.unescape(a["t"]))}</title><link>{URL}/n/{a["k"]}/</link><guid>{URL}/n/{a["k"]}/</guid><pubDate>{data}</pubDate><description>{esc(html.unescape(a["r"]))}</description></item>\n'


escreve('rss.xml', f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>Mahungu</title><link>{URL}/</link><description>{esc(DESC)}</description><language>pt-MZ</language><atom:link href="{URL}/rss.xml" rel="self" type="application/rss+xml"/>\n' +
        ''.join(item(a) for a in RECENTES[:40]) + '</channel></rss>\n')
escreve('llms.txt', f'# Mahungu\n\n> {DESC}\n\nSite de notícias feito em Moçambique, em português. Cada notícia indica as suas fontes no fim.\n\n## Sobre\n\n- [Quem somos e como escrevemos]({URL}/sobre/)\n- [Contacto e correcções]({URL}/contacto/)\n- [RSS]({URL}/rss.xml)\n\n## Notícias recentes\n\n' +
        ''.join(f'- [{html.unescape(a["t"])}]({URL}/n/{a["k"]}/): {html.unescape(a["r"])}\n' for a in RECENTES[:40]))
escreve(f'{INDEXNOW}.txt', INDEXNOW)
escreve('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /redaccao/\n\nSitemap: {URL}/sitemap.xml\n')
if (AQUI / 'redaccao.html').exists():
    escreve('redaccao/index.html', (AQUI / 'redaccao.html').read_text())
escreve('CNAME', DOM + '\n')
escreve('ads.txt', f'google.com, {ADS[3:]}, DIRECT, f08c47fec0942fa0\n')
escreve('.nojekyll', '')
BAND = re.findall(r'<path[^>]*>', LOGO)[0]
escreve('favicon.svg', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-30 -282 1060 1000"><rect x="-30" y="-282" width="1060" height="1000" fill="#030036"/>{BAND}</svg>')
if (AQUI / 'og.png').exists():
    shutil.copy(AQUI / 'og.png', SAI / 'og.png')
shutil.copy(AQUI / 'logo-email.png', SAI / 'logo-email.png')  # cabeçalho da newsletter
print(f'{len(A)} notícias, {len(FOTOS)} com foto, {len(fixas)} páginas fixas -> {SAI}')
