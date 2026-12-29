#!/usr/bin/env python3
"""Monta a newsletter semanal com as notícias dos últimos 7 dias e cria-a no Kit.

    python3 site-novo/newsletter.py ver email.html   só escreve o email num ficheiro
    python3 site-novo/newsletter.py rascunho         cria um rascunho no Kit (KIT_API_KEY)
    python3 site-novo/newsletter.py enviar           envia já a toda a lista (KIT_API_KEY)

Lê as notícias do rss.xml publicado. As da semana escolhem-se em newsletter.json (ate = último dia da escolha).
"""
import datetime, email.utils, html, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

URL = 'https://mahungu.xyz'
MESES = 'Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro'.split()
FOTOS = os.environ.get('FOTOS', URL)  # outra origem das imagens, para ver antes de publicar
HOJE = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).date()
esc = html.escape


def ler(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'newsletter'}), timeout=30) as r:
        return r.read().decode()


def noticias():
    out = {}
    for i in ET.fromstring(ler(URL + '/rss.xml')).iter('item'):
        dia = email.utils.parsedate_to_datetime(i.findtext('pubDate')).date()
        if HOJE - datetime.timedelta(days=7) < dia <= HOJE:
            u = i.findtext('link')
            k = u.rstrip('/').rsplit('/', 1)[1]
            pag = ler(u)
            lugar = re.search(r'#ver-tudo-em-(\w+)', pag.split('<main', 1)[0])
            foto = re.search(r'<figure[^>]*><img src="/img/.*?<figcaption class="d">Foto: (.*?)</figcaption>', pag, re.S)
            out[k] = {'k': k, 't': i.findtext('title'), 'r': i.findtext('description'), 'u': u,
                      'o': lugar.group(1) if lugar else 'mundo', 'g': foto.group(1) if foto else ''}
    return out


def escolhe(N):
    """As notícias escolhidas em newsletter.json; se a escolha já passou do prazo, as mais recentes com foto."""
    E = json.loads((Path(__file__).parent / 'newsletter.json').read_text())
    if E['ate'] >= HOJE.isoformat():
        falta = [k for k in [E['capa'], *E['pais'], *E['contar'], *E['fora']] if k not in N]
        if falta:
            sys.exit(f'Fora dos últimos 7 dias ou não publicadas: {", ".join(falta)}')
        return N[E['capa']], *([N[k] for k in E[g]] for g in ('pais', 'contar', 'fora'))
    print('Escolha da semana por fazer em newsletter.json; uso as mais recentes.')
    moz = [n for n in N.values() if n['g'] and n['o'] == 'mocambique']
    fora = [n for n in N.values() if n['g'] and n['o'] != 'mocambique']
    if len(moz) < 8 or len(fora) < 3:
        sys.exit('Há poucas notícias com foto esta semana; escolhe-as em newsletter.json.')
    return moz[0], moz[1:4], moz[4:8], fora[:3]


L = "font-family:'Familjen Grotesk',Arial,Helvetica,sans-serif;font-weight:600"
I = 'font-family:Inter,Arial,Helvetica,sans-serif'


def foto(n):
    return f'<a href="{n["u"]}"><img src="{FOTOS}/email/{n["k"]}.jpg" width="100%" alt="" style="display:block;width:100%;height:auto;border:0"></a>'


def botao(u, texto, fundo, cor, borda, extra=''):
    return f'<a href="{u}" style="display:inline-block;background:{fundo};color:{cor};border:2px solid {borda};{I};font-size:16px;font-weight:600;line-height:1;padding:14px 22px;text-decoration:none;{extra}">{texto}</a>'


def grande(n):
    if not n['g']:  # sem foto livre: capa só de letra
        return f'<tr><td style="padding:0 0 40px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="background:#030036;padding:40px 24px"><a href="{n["u"]}" style="text-decoration:none;color:#ffffff"><strong style="display:block;{L};font-size:36px;line-height:1.05;letter-spacing:-.7px">{esc(n["t"])}</strong><span style="display:block;padding-top:16px;{I};font-size:16px;line-height:1.5;color:#c9c5e6">{esc(n["r"])}</span></a><p style="margin:20px 0 0">{botao(n["u"], "Ver mais", "#ff5e32", "#030036", "#ff5e32")}</p></td></tr></table></td></tr>'
    return f'<tr><td>{foto(n)}</td></tr><tr><td style="padding:8px 24px 40px"><p style="margin:0 0 12px;{I};font-size:12px;line-height:1.4;color:#5b5772">Foto: {n["g"]}</p><a href="{n["u"]}" style="text-decoration:none;color:#0c0830"><strong style="display:block;{L};font-size:28px;line-height:1.1;letter-spacing:-.5px">{esc(n["t"])}</strong><span style="display:block;padding-top:8px;{I};font-size:16px;line-height:1.5;color:#5b5772">{esc(n["r"])}</span></a><p style="margin:18px 0 0">{botao(n["u"], "Ver mais", "#ffffff", "#030036", "#030036")}</p></td></tr>'


def pares(ns):
    out = ''
    for i in range(0, len(ns), 2):
        cel = [f'<td width="50%" valign="top" style="padding:0 {8 if j == 0 else 24}px 32px {24 if j == 0 else 8}px">{foto(n)}<a href="{n["u"]}" style="display:block;padding-top:12px;text-decoration:none;color:#0c0830;{L};font-size:19px;line-height:1.18">{esc(n["t"])}</a><a href="{n["u"]}" style="display:inline-block;padding:10px 0;color:#c63a0c;{I};font-size:16px;font-weight:600;text-decoration:underline">Ver mais</a></td>' for j, n in enumerate(ns[i:i + 2])]
        out += f'<tr><td><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed"><tr>{"".join(cel)}</tr></table></td></tr>'
    return out


def seccao(nome):
    return f'<tr><td style="padding:24px 24px 20px"><h2 style="margin:0;{L};font-size:40px;line-height:1;letter-spacing:-1px;color:#c63a0c">{nome}</h2></td></tr>'


def monta(p, pais, contar, fora):
    ini = HOJE - datetime.timedelta(days=6)
    de = f'{ini.day}' + (f' de {MESES[ini.month - 1]}' if ini.month != HOJE.month else '')
    datas = f'{de} a {HOJE.day} de {MESES[HOJE.month - 1]} de {HOJE.year}'
    cred = '; '.join(n['g'] for n in [p, *contar, *fora[1:]] if n['g'])
    return f'''<!DOCTYPE html><html lang="pt"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0;background:#ffffff">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff"><tr><td align="center"><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;text-align:left">
<tr><td align="center" style="background:#030036;padding:28px 24px 24px;text-align:center"><a href="{URL}"><img src="{FOTOS}/logo-email.png" width="180" alt="Mahungu" style="display:block;margin:0 auto;border:0;color:#ffffff;{L};font-size:28px"></a><p style="margin:10px 0 0;{I};font-size:14px;line-height:1.4;color:#a9a3d6">Conta-me a semana: {datas}</p></td></tr>
<tr><td>{foto(p)}</td></tr>
<tr><td style="background:#ff5e32;padding:28px 24px 32px"><a href="{p["u"]}" style="text-decoration:none;color:#030036"><h1 style="margin:0;{L};font-size:44px;line-height:1;letter-spacing:-1.2px">{esc(p["t"])}</h1></a><p style="margin:16px 0 24px;{I};font-size:17px;line-height:1.5;color:#030036">{esc(p["r"])}</p>{botao(p["u"], "Ver mais", "#030036", "#ffffff", "#030036")}</td></tr>
<tr><td style="height:24px;font-size:0;line-height:0">&nbsp;</td></tr>
{seccao('Cá dentro')}{''.join(map(grande, pais))}
{seccao('Para contar a alguém')}{pares(contar)}
{seccao('Lá fora')}{grande(fora[0])}{pares(fora[1:])}
<tr><td style="padding:16px 24px 24px">{botao(URL, "Ver mais notícias", "#ff5e32", "#030036", "#ff5e32", "display:block;text-align:center;padding:20px 22px;font-size:18px")}</td></tr>
<tr><td style="padding:24px 24px 32px;{I};font-size:14px;line-height:1.5;color:#5b5772"><p style="margin:0 0 12px">Se isto te serviu, reencaminha a alguém.</p><p style="margin:0 0 12px;font-size:12px">Fotos recortadas. As que não têm crédito junto: {cred}.</p><p style="margin:0">Recebes este email porque te inscreveste no site. <a href="{{{{ unsubscribe_url }}}}" style="color:#0c0830">Sair da lista</a><br>{{{{ address }}}}</p></td></tr>
</table></td></tr></table></body></html>'''


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else ''
    if modo not in ('ver', 'rascunho', 'enviar'):
        sys.exit(__doc__)
    N = noticias()
    if len(N) < 4:
        sys.exit(f'Só há {len(N)} notícias esta semana; não se cria newsletter.')
    p, *grupos = escolhe(N)
    corpo = monta(p, *grupos)
    if modo == 'ver':
        open(sys.argv[2], 'w').write(corpo)
        return
    agora = datetime.datetime.now(datetime.timezone.utc)
    dados = {'subject': p['t'], 'preview_text': p['r'][:140], 'content': corpo, 'description': f'Newsletter {HOJE}',
             'public': False, 'published_at': agora.isoformat(), 'subscriber_filter': [],
             'send_at': agora.isoformat() if modo == 'enviar' else None}
    if os.environ.get('KIT_TEMPLATE'):
        dados['email_template_id'] = int(os.environ['KIT_TEMPLATE'])
    r = urllib.request.Request('https://api.kit.com/v4/broadcasts', json.dumps(dados).encode(),
                               {'Content-Type': 'application/json', 'X-Kit-Api-Key': os.environ['KIT_API_KEY']})
    with urllib.request.urlopen(r, timeout=60) as x:
        print('Criada no Kit:', json.load(x)['broadcast']['id'], modo)


main()
