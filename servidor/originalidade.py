"""Originalidade: o que o TikTok e o Kwai consideram conteúdo original, e quanto um corte se transformou de verdade.

Regras pesquisadas em 30/11/2026 (conferir de tempos em tempos, as redes mudam):

TikTok (programa de recompensas e recomendação no Para Você)
  - NÃO original: vídeo copiado de outra pessoa (inclusive com marca d'água de outra rede), "reproduzido com pequenas
    modificações" (mudar velocidade, filtro, texto fixo, figurinha, pôr logo/moldura), compilação de vídeos de terceiros
    "sem ideias novas e pessoais", Dueto/Costura, só fotos ou só texto, música com direitos tocando por mais de 1 minuto.
  - Original: "criado, filmado e produzido por você", mostrando sua opinião, conhecimento ou criatividade:
    comentário/narração própria, contexto, análise, estrutura própria juntando vários momentos.
  - Recompensas exigem vídeo com 1 minuto ou mais e 1.000 views no Para Você.
Kwai (central de ajuda, "O que é vídeo original?", atualizado em 18/06/2026)
  - Original = vídeo gravado e produzido pelo próprio criador, COM O CRIADOR APARECENDO no vídeo.
  - Vídeo feito com material da internet ou que reproduz obra de outros NÃO é original e não entra na monetização.
  - Conteúdo de terceiros sem autorização é removido; marca d'água de outra rede derruba aprovação e impulsionamento.

Consequência prática para o editor: zoom, espelhar, acelerar, filtro de cor, moldura, logo, desfoque de fundo e
legenda são "pequenas modificações" e não contam ponto nenhum. O que conta é o que só o canal traz: a voz e a opinião
do criador, o rosto dele reagindo e uma montagem com ideia própria. Truques para enganar a detecção de cópia
(espelhar, mudar o tom, cortar a borda) não são feitos aqui: não tornam o vídeo original e podem derrubar a conta.
"""
from __future__ import annotations

FONTES = {
    'tiktok': 'Regras do programa de recompensas do TikTok (conteúdo não original) e critérios do feed Para Você',
    'kwai': 'https://www.kwai.com/support/ugc-subsidy/what-is-an-original-video',
}

# o que NÃO conta (aparece no relatório para ninguém achar que resolve)
COSMETICOS = {'zoom': 'zoom', 'reframe': 'enquadramento/desfoque de fundo', 'fade': 'transição', 'loudnorm': 'volume normalizado',
              'caption': 'legenda', 'template': 'logo, moldura e cores do canal', 'animacao': 'animações (zoom, tremor, clarão, barra)',
              'estilo': 'estilo visual/filtro de cor'}

# pontos de cada sinal de transformação (0 a 100 no total)
PONTOS = {
    'comentario_gravado': 40,   # a sua voz, gravada por você, comentando o momento
    'comentario_ia': 30,        # comentário escrito para o momento e narrado em português (voz sintética)
    'rosto_do_corte': 30,       # a sua reação gravada para ESTE corte
    'rosto_generico': 8,        # um vídeo de rosto repetido em todos os cortes (fraco: não é reação ao momento)
    'estrutura': 20,            # vários momentos de pontos diferentes do vídeo, montados numa ordem própria
    'traducao': 8,              # fala traduzida/legendada em português (ajuda, mas sozinha é "pequena modificação")
}
DISTANCIA_MOMENTO_MS = 8000     # dois trechos a mais de 8 s de distância na fonte = dois momentos diferentes


def _efeito(plano: dict, tipo: str) -> dict | None:
    return next((e for e in plano.get('effects') or [] if e.get('tipo') == tipo), None)


def momentos(plano: dict) -> int:
    """Quantos momentos diferentes da fonte o corte junta (tirar uma pausa não conta como momento novo)."""
    cl = plano.get('clips') or []
    if not cl:
        return 0
    n = 1
    for a, b in zip(cl, cl[1:]):
        if b['in_ms'] < a['in_ms'] or b['in_ms'] - a['out_ms'] > DISTANCIA_MOMENTO_MS:
            n += 1
    return n


def avaliar(plano: dict, ctx: dict | None = None) -> dict:
    """ctx: dur (s), traduzido (bool), rosto ('corte'|'generico'|None), comentario ('gravado'|'ia'|None, sobrepõe o plano),
    terceiros (bool: o material é de outro canal), autorizado (bool).
    Devolve pontos, nível, o que contou, o que não conta, o que falta e a leitura para cada rede."""
    ctx = ctx or {}
    contou, falta = [], []
    pts = 0
    com = _efeito(plano, 'comentario')
    fonte_com = ctx.get('comentario') or (com.get('fonte') if com else None)
    if fonte_com == 'gravado':
        pts += PONTOS['comentario_gravado']
        contou.append('Comentário com a sua voz')
    elif fonte_com == 'ia':
        pts += PONTOS['comentario_ia']
        contou.append('Comentário próprio narrado em português')
    else:
        falta.append('Comentário/narração própria (contexto e opinião sobre o momento)')
    rosto = ctx.get('rosto') or ('generico' if _efeito(plano, 'facecam') else None)
    if rosto == 'corte':
        pts += PONTOS['rosto_do_corte']
        contou.append('Sua reação gravada para este corte')
    elif rosto == 'generico':
        pts += PONTOS['rosto_generico']
        contou.append('Vídeo de rosto (o mesmo em todos os cortes: conta pouco)')
        falta.append('Reação gravada para este corte (o Kwai exige o criador aparecendo)')
    else:
        falta.append('Seu rosto no vídeo (o Kwai exige o criador aparecendo)')
    n = momentos(plano)
    if n >= 2:
        pts += PONTOS['estrutura']
        contou.append(f'Montagem própria com {n} momentos diferentes')
    if ctx.get('traduzido'):
        pts += PONTOS['traducao']
        contou.append('Fala traduzida para português')
    pts = min(100, pts)
    nivel = 'forte' if pts >= 50 else 'medio' if pts >= 25 else 'fraco'
    nao_conta = [v for k, v in COSMETICOS.items()
                 if (k == 'template' and plano.get('template_id')) or (k == 'estilo' and ctx.get('estilo_visual')) or _efeito(plano, k)]
    dur = float(ctx.get('dur') or sum(c['out_ms'] - c['in_ms'] for c in plano.get('clips') or []) / 1000)
    terceiros = ctx.get('terceiros', True)

    tk_avisos = []
    if dur < 60:
        tk_avisos.append(f'Tem {dur:.0f}s: o programa de recompensas só paga vídeos com 1 minuto ou mais.')
    if terceiros and not ctx.get('autorizado', True):
        tk_avisos.append('Sem autorização do dono do vídeo: não postar.')
    tiktok = {'forte': ('provavel', 'Transformação forte: tem ideia e voz próprias. Ainda depende da revisão do TikTok.'),
              'medio': ('risco', 'Transformação média: pode ser marcado como não original. Somar a sua voz ou o seu rosto ajuda.'),
              'fraco': ('nao', 'Só pequenas modificações: o TikTok trata como não original (alcance menor e sem recompensa).')}[nivel]
    if not terceiros:
        tiktok = ('provavel', 'Material seu: original.')
    rosto_real = rosto == 'corte'
    if not terceiros and rosto_real:
        kwai = ('provavel', 'Gravado por você e com você aparecendo: é o que o Kwai chama de original.')
    elif rosto_real and fonte_com == 'gravado':
        kwai = ('risco', 'Você aparece e comenta, mas a base é material de outro canal. Para o programa de originais do Kwai, '
                         'o mais seguro é o seu vídeo ser a parte principal (o corte entra como apoio).')
    else:
        kwai = ('nao', 'Pela regra do Kwai, vídeo com material da internet ou de outro criador não é original sem você gravando e '
                       'aparecendo. Pode postar (com autorização), mas não entra na monetização de originais.')
    return {'pontos': pts, 'nivel': nivel, 'contou': contou, 'nao_conta': nao_conta, 'falta': falta, 'momentos': n,
            'redes': {'tiktok': {'leitura': tiktok[0], 'texto': tiktok[1], 'avisos': tk_avisos},
                      'kwai': {'leitura': kwai[0], 'texto': kwai[1], 'avisos': []}},
            'fontes': FONTES}


def minimo_ok(nivel: str, exigido: str) -> bool:
    ordem = ['fraco', 'medio', 'forte']
    return ordem.index(nivel) >= ordem.index(exigido if exigido in ordem else 'medio')
