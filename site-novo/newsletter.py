#!/usr/bin/env python3
"""Monta a newsletter semanal com as notícias dos últimos 7 dias e cria-a no Kit.

    python3 site-novo/newsletter.py ver email.html   só escreve o email num ficheiro
    python3 site-novo/newsletter.py rascunho         cria um rascunho no Kit (KIT_API_KEY)
    python3 site-novo/newsletter.py enviar           envia já a toda a lista (KIT_API_KEY)

Lê as notícias do rss.xml publicado; o lugar (Moçambique, África, mundo) vem do site.
"""
import datetime, email.utils, html, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

URL = 'https://mahungu.xyz'
MESES = 'Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro'.split()
LUGARES = [('mocambique', 'Moçambique', 4), ('africa', 'África', 2), ('mundo', 'Mundo', 2)]
HOJE = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).date()
esc = html.escape


def ler(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'newsletter'}), timeout=30) as r:
        return r.read().decode()


def noticias():
    out = []
    for i in ET.fromstring(ler(URL + '/rss.xml')).iter('item'):
        dia = email.utils.parsedate_to_datetime(i.findtext('pubDate')).date()
        if HOJE - datetime.timedelta(days=7) < dia <= HOJE:
            u = i.findtext('link')
            pag = ler(u)
            lugar = re.search(r'#ver-tudo-em-(\w+)', pag.split('<main', 1)[0])
            foto = re.search(r'<figure[^>]*><img src="(/img/[^"]+)".*?<figcaption class="d">(.*?)</figcaption>', pag, re.S)
            out.append({'t': i.findtext('title'), 'r': i.findtext('description'), 'u': u,
                        'o': lugar.group(1) if lugar else 'mundo', 'f': foto.groups() if foto else None})
    return out


def escolhe(N):
    """A principal é a mais recente de Moçambique com foto; as outras seguem a ordem do site."""
    p = next((n for n in N if n['o'] == 'mocambique' and n['f']), N[0])
    return p, [(nome, [n for n in N if n is not p and n['o'] == o][:q]) for o, nome, q in LUGARES]


def monta(p, grupos):
    L = "font-family:'Familjen Grotesk',Arial,Helvetica,sans-serif"
    I = 'font-family:Inter,Arial,Helvetica,sans-serif'
    ini = HOJE - datetime.timedelta(days=6)
    de = f'{ini.day}' + (f' de {MESES[ini.month - 1]}' if ini.month != HOJE.month else '')
    datas = f'{de} a {HOJE.day} de {MESES[HOJE.month - 1]} de {HOJE.year}'
    foto = f'<a href="{p["u"]}"><img src="{URL}{p["f"][0]}" width="600" alt="" style="display:block;width:100%;height:auto;border:0"></a><p style="margin:8px 24px 0;{I};font-size:12px;line-height:1.4;color:#5b5772">{p["f"][1]}</p>' if p['f'] else ''
    corpo = ''
    for nome, L_ in grupos:
        if L_:
            corpo += f'<tr><td style="padding:40px 24px 0"><h2 style="margin:0;padding:0 0 8px;border-bottom:2px solid #030036;{L};font-size:16px;line-height:1.3;color:#c63a0c">{nome}</h2></td></tr>'
            corpo += ''.join(f'<tr><td style="padding:20px 24px 0"><a href="{n["u"]}" style="text-decoration:none;color:#0c0830"><strong style="display:block;{L};font-size:21px;line-height:1.2;font-weight:600">{esc(n["t"])}</strong><span style="display:block;padding-top:6px;{I};font-size:16px;line-height:1.5;color:#5b5772">{esc(n["r"])}</span></a></td></tr>' for n in L_)
    return f'''<!DOCTYPE html><html lang="pt"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0;background:#ffffff">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff"><tr><td align="center"><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;text-align:left">
<tr><td style="background:#030036;padding:28px 24px"><a href="{URL}"><img src="{URL}/logo-email.png" width="180" alt="Mahungu" style="display:block;border:0;color:#ffffff;{L};font-size:28px"></a><p style="margin:10px 0 0;{I};font-size:14px;line-height:1.4;color:#a9a3d6">Conta-me a semana: {datas}</p></td></tr>
<tr><td>{foto}</td></tr>
<tr><td style="padding:24px 24px 0"><a href="{p["u"]}" style="text-decoration:none;color:#0c0830"><h1 style="margin:0;{L};font-size:32px;line-height:1.08;font-weight:600;letter-spacing:-.5px">{esc(p["t"])}</h1></a><p style="margin:14px 0 20px;{I};font-size:17px;line-height:1.5;color:#0c0830">{esc(p["r"])}</p><a href="{p["u"]}" style="display:inline-block;background:#ff5e32;color:#030036;{I};font-size:16px;font-weight:600;line-height:1;padding:16px 22px;text-decoration:none">Ler a notícia</a></td></tr>
{corpo}
<tr><td style="padding:48px 24px 32px;{I};font-size:14px;line-height:1.5;color:#5b5772"><p style="margin:0 0 12px">Mais notícias em <a href="{URL}" style="color:#0c0830">mahungu.xyz</a>. Se isto te serviu, reencaminha a alguém.</p><p style="margin:0">Recebes este email porque te inscreveste no site. <a href="{{{{ unsubscribe_url }}}}" style="color:#0c0830">Sair da lista</a><br>{{{{ address }}}}</p></td></tr>
</table></td></tr></table></body></html>'''


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else ''
    if modo not in ('ver', 'rascunho', 'enviar'):
        sys.exit(__doc__)
    N = noticias()
    if len(N) < 4:
        sys.exit(f'Só há {len(N)} notícias esta semana; não se cria newsletter.')
    p, grupos = escolhe(N)
    corpo = monta(p, grupos)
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
