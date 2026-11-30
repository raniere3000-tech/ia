"""Animações do editor (Agente 5) ligadas ao que acontece no corte.

Diferente do estilo visual (visual_presets.py, cor/grão/moldura iguais do começo ao fim), aqui o movimento acompanha o vídeo:
  - entrada: o vídeo abre com um zoom que assenta em 0,6 s (prende o primeiro segundo);
  - impacto: nos picos de som (explosão, batida, grito) o quadro dá um "soco" de zoom e treme rapidinho;
  - clarão: um flash curto quando a montagem pula para outro momento (não nas pausas tiradas);
  - barra: uma barra fina embaixo mostra quanto falta (ajuda a pessoa a ficar até o fim).

Importante: pelas regras do TikTok, efeito e filtro são "pequenas modificações" e não deixam o vídeo original
(ver originalidade.py). Isto melhora o acabamento e a retenção; não muda a nota de originalidade.
Só números entram no comando do FFmpeg. Só biblioteca padrão do Python.
"""
from __future__ import annotations

import array
import re
import subprocess
from pathlib import Path

JANELA = 0.1             # segundos por medida de volume
ZOOM_ENTRADA = 0.12      # abre 12% mais perto e assenta
DUR_ENTRADA = 0.6
ZOOM_IMPACTO = 0.14      # soco de zoom no pico (com intensidade 1)
TREMOR_PX = 0.012        # tremor máximo, em fração da largura
DUR_TREMOR = 0.3
MAX_PICOS = 5
ESPACO_PICOS = 4.0       # no máximo um pico a cada 4 s


def niveis(arq: Path, sr: int = 8000) -> list[float]:
    """Volume (RMS) a cada 0,1 s do áudio do arquivo. Vazio se não houver som."""
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(arq), '-vn', '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return []
    a = array.array('h')
    a.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
    n = int(sr * JANELA)
    out = []
    for i in range(0, len(a) - n + 1, n):
        bloco = a[i:i + n]
        out.append((sum(x * x for x in bloco) / n) ** 0.5)
    return out


def picos(niv: list[float], dur: float, max_picos: int = MAX_PICOS) -> list[float]:
    """Momentos de impacto: janelas bem mais altas que o normal do corte, longe do começo, do fim e umas das outras."""
    if len(niv) < 20:
        return []
    ordenado = sorted(niv)
    mediana = ordenado[len(ordenado) // 2] or 1.0
    alto = ordenado[int(len(ordenado) * 0.97)]
    limite = max(mediana * 2.2, alto * 0.85)
    cand = []
    for i in range(1, len(niv) - 1):
        t = i * JANELA
        if niv[i] >= limite and niv[i] >= niv[i - 1] and niv[i] >= niv[i + 1] and 1.0 <= t <= dur - 0.8:
            cand.append((niv[i], t))
    escolhidos: list[float] = []
    for _v, t in sorted(cand, reverse=True):
        if all(abs(t - x) >= ESPACO_PICOS for x in escolhidos):
            escolhidos.append(t)
        if len(escolhidos) >= max_picos:
            break
    return sorted(round(t, 2) for t in escolhidos)


def emendas(plano: dict, distancia_ms: int = 8000) -> list[float]:
    """Onde, no vídeo final, a montagem pula para outro momento da fonte (as pausas tiradas não contam)."""
    cl = plano.get('clips') or []
    out, pos = [], 0.0
    for a, b in zip(cl, cl[1:]):
        pos += (a['out_ms'] - a['in_ms']) / 1000
        if b['in_ms'] < a['in_ms'] or b['in_ms'] - a['out_ms'] > distancia_ms:
            out.append(round(pos, 2))
    return out


def _cor(c: str | None) -> str:
    return '0x' + c.lstrip('#') if c and re.fullmatch(r'#?[0-9A-Fa-f]{6}', c) else '0xFFFFFF'


def grafo(L: int, A: int, dur: float, ef: dict, pk: list[float], em: list[float], cor: str | None = None) -> str:
    """Cadeia de filtros (entrada [0:v], saída [v]) para o efeito 'animacao' do plano."""
    zoom = ['1']
    if ef.get('entrada', 0) >= 0.5:
        zoom.append(f'{ZOOM_ENTRADA:.3f}*max(0,1-t/{DUR_ENTRADA})*max(0,1-t/{DUR_ENTRADA})')
    imp = float(ef.get('impacto', 0))
    dx = ['0']
    if imp > 0 and pk:
        z = ZOOM_IMPACTO * imp
        for p in pk:
            zoom.append(f'{z:.3f}*exp(-pow((t-{p:.2f})/0.16,2))')
        amp = TREMOR_PX * imp * L
        dx = [f'{amp:.1f}*sin(t*95)*between(t,{p:.2f},{p + DUR_TREMOR:.2f})' for p in pk]
    cadeia = []
    if len(zoom) > 1:
        Z = '(' + '+'.join(zoom) + ')'
        X = f"(iw-{L})/2+({'+'.join(dx)})"
        cadeia.append(f"scale=w='trunc({L}*{Z}/2)*2':h='trunc({A}*{Z}/2)*2':eval=frame,"
                      f"crop={L}:{A}:x='max(0,min(iw-{L},{X}))':y='(ih-{A})/2'")
    if ef.get('flash', 0) >= 0.5 and em:
        quando = '+'.join(f'between(t,{e:.2f},{e + 0.09:.2f})' for e in em)
        cadeia.append(f"eq=brightness=0.38:contrast=0.85:enable='{quando}'")
    if ef.get('barra', 0) >= 0.5 and dur > 0:
        h = max(4, A // 160)
        cadeia.append(f"drawbox=x=0:y=ih-{h}:w='iw*min(1,t/{dur:.3f})':h={h}:color={_cor(cor)}@0.85:t=fill")
    if not cadeia:
        return '[0:v]null[v]'
    return '[0:v]' + ','.join(cadeia) + ',setsar=1[v]'
