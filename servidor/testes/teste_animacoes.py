"""Animações do editor ligadas ao conteúdo: entrada, soco + tremor nos picos de som, clarão nas emendas, barra.

Rodar:  python servidor/testes/teste_animacoes.py      (precisa de FFmpeg; sem internet)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix='animacoes-'))
os.environ['DADOS'] = str(TMP / 'dados')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import animacoes as an  # noqa: E402
import contratos as ct  # noqa: E402
import editor_ia as ed  # noqa: E402
import originalidade as og  # noqa: E402

ok = falhas = 0


def check(c, m):
    global ok, falhas
    ok += bool(c)
    falhas += not c
    print(('  ok  ' if c else '  FALHOU: ') + m)


def quadro(arq, t):
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(t), '-i', str(arq), '-frames:v', '1', '-vf', 'scale=54:96,format=gray',
                        '-f', 'rawvideo', '-'], capture_output=True)
    return r.stdout


def dif(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))


fonte = TMP / 'fonte.mp4'
subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=540x960:d=10:r=30', '-f', 'lavfi', '-i',
                "aevalsrc='0.05*sin(2*PI*300*t)+0.9*sin(2*PI*120*t)*between(t,3,3.2)+0.9*sin(2*PI*120*t)*between(t,7.5,7.7)':s=44100:d=10",
                '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', str(fonte)], check=True)

print('1. Achar os momentos')
pk = an.picos(an.niveis(fonte), 10)
check(len(pk) == 2 and abs(pk[0] - 3.1) < 0.25 and abs(pk[1] - 7.6) < 0.25, f'acha os dois estouros de som ({pk})')
check(an.picos([1.0] * 100, 10) == [], 'som constante: nenhum pico inventado')
plano_m = {'clips': [{'in_ms': 0, 'out_ms': 5000}, {'in_ms': 5800, 'out_ms': 9000}, {'in_ms': 40000, 'out_ms': 42000}]}
check(an.emendas(plano_m) == [8.2], 'clarão só onde pula para outro momento (pausa tirada não conta)')

print('2. Plano e contrato')
tpl = {'zoom': 1.0, 'legenda': 'nenhuma', 'loudnorm': False, 'cor_destaque': '#FFE14D'}
cfg = {'ligado': True, 'entrada': True, 'impacto': 0.6, 'flash': True, 'barra': True}
p = ed.plano_do_corte({'ini': 0, 'fim': 10}, tpl, 10, anim=cfg)
check(ed._efeito(p, 'animacao') == {'tipo': 'animacao', 'entrada': 1.0, 'impacto': 0.6, 'flash': 1.0, 'barra': 1.0}, 'plano sai com a animação')
check(not ed._efeito(ed.plano_do_corte({'ini': 0, 'fim': 10}, tpl, 10, anim=dict(cfg, ligado=False)), 'animacao'), 'desligada: sem animação')
try:
    ct.validar_plano(dict(p, effects=[{'tipo': 'animacao', 'entrada': 1, 'impacto': 3, 'flash': 0, 'barra': 0}]))
    check(False, 'impacto fora de 0 a 1 é recusado')
except ct.ErroContrato:
    check(True, 'impacto fora de 0 a 1 é recusado')

print('3. Render')
saida = TMP / 'saida.mp4'
ed._passo_animacao(fonte, p, saida, '#FFE14D')
pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'csv=p=0', str(saida)],
                    capture_output=True, text=True).stdout
check('540,960' in pr and 'audio' in pr, 'mesmo tamanho de tela e o som continua')
neutro = dif(quadro(fonte, 5.5), quadro(saida, 5.5))
pico = dif(quadro(fonte, 3.1), quadro(saida, 3.1))
entrada = dif(quadro(fonte, 0.05), quadro(saida, 0.05))
check(pico > neutro * 3, f'no pico o quadro muda (zoom/tremor): {pico:.1f} contra {neutro:.1f} no resto')
check(entrada > neutro * 3, f'a abertura começa com zoom: {entrada:.1f}')
barra_fim = quadro(saida, 9.9)[-54:]
check(sum(barra_fim) / 54 > 150, 'barra de progresso cheia no fim')

print('4. Originalidade: animação não conta ponto')
a = og.avaliar(p, {'estilo_visual': 'gamer_neon'})
check(a['pontos'] == 0 and 'animações (zoom, tremor, clarão, barra)' in a['nao_conta'] and 'estilo visual/filtro de cor' in a['nao_conta'],
      'zoom, tremor, clarão, barra e filtro aparecem em "não conta"')

print(f'\n{ok} ok, {falhas} falhas')
sys.exit(1 if falhas else 0)
