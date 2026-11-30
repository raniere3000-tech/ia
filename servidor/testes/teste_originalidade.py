"""Originalidade (regras do TikTok e do Kwai): o editor põe a voz e o rosto do canal; o diretor mede e pode exigir.

Rodar:  python servidor/testes/teste_originalidade.py
Sem internet: a IA (texto e voz) é trocada por áudios sintéticos; precisa de FFmpeg.
"""
import os
os.environ.setdefault('ESTEIRA_COMPLETA', '0')
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix='originalidade-'))
os.environ['DADOS'] = str(TMP / 'dados')
os.environ['BANCO_ARQ'] = str(TMP / 'dados' / 'database' / 'studio.sqlite')
os.environ.pop('PIPELINE_V2', None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import banco as db  # noqa: E402
import contratos as ct  # noqa: E402
import diretor_qualidade as dq  # noqa: E402
import editor_ia as ed  # noqa: E402
import originalidade as og  # noqa: E402
import pipeline as pl  # noqa: E402

db.migrar()
ok = falhas = 0


def check(c, m):
    global ok, falhas
    ok += bool(c)
    falhas += not c
    print(('  ok  ' if c else '  FALHOU: ') + m)


def ff(*a):
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', *a], check=True)


def sonda(arq):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,width,height', '-of', 'json', str(arq)],
                       capture_output=True, text=True)
    return json.loads(r.stdout)


def volume_medio(arq, a, b):
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'info', '-ss', str(a), '-t', str(b - a), '-i', str(arq), '-af', 'volumedetect', '-f', 'null', '-'],
                       capture_output=True, text=True)
    linha = [x for x in r.stderr.splitlines() if 'mean_volume' in x]
    return float(linha[0].split(':')[1].split()[0]) if linha else -99


tpl = {'zoom': 1.1, 'enquadramento': 'desfoque', 'legenda': 'destaque', 'tamanho': 'medio', 'loudnorm': True, 'modelo': 'm1'}

print('1. Regras: o que conta e o que não conta')
so_cosmetico = ed.plano_do_corte({'ini': 0, 'fim': 70}, tpl, 80)
a = og.avaliar(so_cosmetico, {'terceiros': True})
check(a['nivel'] == 'fraco' and a['pontos'] == 0, 'zoom, desfoque, legenda, volume e template não contam ponto')
check('zoom' in a['nao_conta'] and 'legenda' in a['nao_conta'] and 'logo, moldura e cores do canal' in a['nao_conta'], 'o relatório lista o que não conta')
check(a['redes']['tiktok']['leitura'] == 'nao' and a['redes']['kwai']['leitura'] == 'nao', 'só cosmético: TikTok e Kwai tratam como não original')
com_ia = dict(so_cosmetico, effects=so_cosmetico['effects'] + [{'tipo': 'comentario', 'fonte': 'ia', 'volume_original': 0.22}])
check(og.avaliar(com_ia)['nivel'] == 'medio', 'comentário próprio narrado sobe para médio')
forte = og.avaliar(com_ia, {'rosto': 'corte', 'comentario': 'gravado'})
check(forte['nivel'] == 'forte' and forte['redes']['tiktok']['leitura'] == 'provavel', 'sua voz + sua reação: forte no TikTok')
check(forte['redes']['kwai']['leitura'] == 'risco', 'Kwai: material de outro canal continua arriscado mesmo com rosto e voz')
check(og.avaliar(so_cosmetico, {'terceiros': False, 'rosto': 'corte'})['redes']['kwai']['leitura'] == 'provavel', 'Kwai: gravado por você e aparecendo = original')
check(og.avaliar(com_ia, {'rosto': 'generico'})['pontos'] == 30 + 8, 'rosto repetido em todos os cortes conta pouco')
mont = dict(so_cosmetico, clips=[{'source': 'principal', 'in_ms': 0, 'out_ms': 20000}, {'source': 'principal', 'in_ms': 50000, 'out_ms': 70000}])
check(og.momentos(mont) == 2 and og.avaliar(mont)['pontos'] == 20, 'dois momentos distantes = montagem própria')
pausa = dict(so_cosmetico, clips=[{'source': 'principal', 'in_ms': 0, 'out_ms': 20000}, {'source': 'principal', 'in_ms': 21500, 'out_ms': 40000}])
check(og.momentos(pausa) == 1, 'tirar uma pausa não conta como momento novo')
check(any('1 minuto' in x for x in og.avaliar(ed.plano_do_corte({'ini': 0, 'fim': 40}, tpl, 80))['redes']['tiktok']['avisos']),
      'avisa que menos de 1 min não entra nas recompensas do TikTok')

print('2. Contrato do plano')
check(ct.validar_plano(com_ia)['effects'][-1] == {'tipo': 'comentario', 'fonte': 'ia', 'volume_original': 0.22}, 'efeito comentário aceito')
try:
    ct.validar_plano(dict(so_cosmetico, effects=[{'tipo': 'facecam', 'posicao': 'centro', 'largura': 0.3}]))
    check(False, 'posição de rosto fora da lista é recusada')
except ct.ErroContrato:
    check(True, 'posição de rosto fora da lista é recusada')
try:
    ct.validar_plano(dict(so_cosmetico, effects=[{'tipo': 'espelhar'}]))
    check(False, 'espelhar não existe no editor')
except ct.ErroContrato:
    check(True, 'espelhar não existe no editor (truque contra detecção não é feito)')
n, f = ed.corrigir(so_cosmetico, [{'acao': 'adicionar_comentario'}])
n2, f2 = ed.corrigir(n, [{'acao': 'adicionar_comentario'}])
check(ed._efeito(n, 'comentario') and f and not f2, 'diretor pede comentário: entra uma vez só')

print('3. Render: voz do canal por cima e rosto no canto')
fonte = TMP / 'fonte.mp4'
ff('-f', 'lavfi', '-i', 'testsrc2=s=540x960:d=12:r=30', '-f', 'lavfi', '-i', 'sine=f=300:d=12', '-c:v', 'libx264', '-preset', 'ultrafast',
   '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', str(fonte))
voz1, voz2 = TMP / 'abertura.wav', TMP / 'fechamento.wav'
ff('-f', 'lavfi', '-i', 'sine=f=900:d=2', '-ar', '24000', '-ac', '1', str(voz1))
ff('-f', 'lavfi', '-i', 'sine=f=900:d=2', '-ar', '24000', '-ac', '1', str(voz2))
pasta_o = ed.pasta_originalidade()
ff('-f', 'lavfi', '-i', 'testsrc=s=320x320:d=3:r=30', '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', str(pasta_o / 'rosto.mp4'))
check(ed.rosto_para('c1') == (pasta_o / 'rosto.mp4', 'generico'), 'acha o rosto genérico na pasta de originalidade')
ff('-f', 'lavfi', '-i', 'testsrc=s=320x320:d=3:r=30', '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', str(pasta_o / 'rostos' / 'c1.mp4'))
check(ed.rosto_para('c1')[1] == 'corte', 'a reação gravada para o corte tem prioridade')
cfg = dict(ed.cfg_originalidade(), ligado=True)
orig = {'cfg': cfg, 'comentario': {'fonte': 'ia', 'linhas': [{'arquivo': str(voz1), 'ini': 0.3, 'dur': 2.0, 'texto': 'a'},
                                                             {'arquivo': str(voz2), 'ini': 9.6, 'dur': 2.0, 'texto': 'b'}]},
        'rosto': pasta_o / 'rostos' / 'c1.mp4', 'rosto_tipo': 'corte'}
plano = ed.plano_do_corte({'ini': 0, 'fim': 12}, tpl, 12, orig=orig)
check(ed._efeito(plano, 'comentario') and ed._efeito(plano, 'facecam'), 'plano inicial já sai com comentário e rosto')
saida = TMP / 'saida.mp4'
ed._passo_originalidade(fonte, plano, orig, saida)
s = sonda(saida)
check(abs(float(s['format']['duration']) - 12) < 0.4, f'duração mantida ({float(s["format"]["duration"]):.2f}s)')
check({x['codec_type'] for x in s['streams']} == {'video', 'audio'}, 'saída com imagem e som')
check([x for x in s['streams'] if x['codec_type'] == 'video'][0]['width'] == 540, 'mesmo tamanho de tela da base')
sem_voz = TMP / 'sem_voz.mp4'
ed._passo_originalidade(fonte, dict(plano, effects=[e for e in plano['effects'] if e['tipo'] != 'facecam']),
                        dict(orig, comentario={'fonte': 'ia', 'linhas': []}), sem_voz)
check(sonda(sem_voz)['format']['duration'], 'sem linhas de comentário: segue sem quebrar')
v_meio, v_fala = volume_medio(saida, 5, 8), volume_medio(saida, 0.5, 2)
check(v_fala > v_meio - 1, f'voz do canal audível na abertura ({v_fala:.1f} dB vs {v_meio:.1f} dB)')

print('4. Diretor: mede, avisa e (se você quiser) exige')
ctx_fraco = {'aspecto': '9:16', 'sem_audio_ok': True, 'direitos_ok': True,
             'originalidade': ed.ctx_originalidade(so_cosmetico, {'cfg': dict(cfg, exigir='nao')})}
r = dq.avaliar_final(fonte, ctx_fraco)
check(r['originalidade']['nivel'] == 'fraco' and not any(b['category'] == 'originalidade' for b in r['blocking_findings']),
      'sem exigir: só aviso, não bloqueia')
check(any(f['category'] == 'originalidade' and f['action'] == {'acao': 'adicionar_comentario'} for f in r['findings']),
      'o aviso já diz ao editor o que fazer')
ctx_exige = dict(ctx_fraco, originalidade=ed.ctx_originalidade(so_cosmetico, {'cfg': dict(cfg, exigir='medio')}))
r2 = dq.avaliar_final(fonte, ctx_exige)
check(any(b['category'] == 'originalidade' for b in r2['blocking_findings']) and not r2['passed'], 'exigindo médio: fraco é bloqueado')
check(not any(f['category'] == 'originalidade' for f in dq.avaliar_final(fonte, {'aspecto': '9:16', 'sem_audio_ok': True})['findings']),
      'sem a camada ligada nada muda no diretor')

print('5. Ciclo editor <-> diretor: o diretor exige e o editor põe o comentário')
orig2 = {'cfg': dict(cfg, exigir='medio'), 'comentario': None, 'rosto': None, 'rosto_tipo': None,
         'gerar': lambda pal, d: {'fonte': 'ia', 'linhas': [{'arquivo': str(voz1), 'ini': 0.3, 'dur': 2.0, 'texto': 'a'}]}}
p0 = ed.plano_do_corte({'ini': 0, 'fim': 12}, tpl, 12, orig=orig2)
check(not ed._efeito(p0, 'comentario'), 'começa sem comentário (a IA não tinha feito)')
renders = []


def render(p):
    destino = TMP / f'r{len(renders)}.mp4'
    renders.append(p)
    if ed._efeito(p, 'comentario') and not (orig2.get('comentario') or {}).get('linhas'):
        orig2['comentario'] = orig2['gerar']([], 12)
    ed._passo_originalidade(fonte, p, orig2, destino)
    return destino


run = pl.criar('corte', 'c-orig', 'originalidade')
res = ed.rodar(run['id'], 'c-orig', p0, render,
               lambda p: {'aspecto': '9:16', 'sem_audio_ok': True, 'direitos_ok': True, 'originalidade': ed.ctx_originalidade(p, orig2)}, dur_fonte=12)
check(len(renders) == 2 and ed._efeito(renders[1], 'comentario'), 'o editor refez com o comentário')
check(res['relatorio']['originalidade']['nivel'] == 'medio', 'a nova versão chegou a médio')
check(not any(b['category'] == 'originalidade' for b in res['relatorio']['blocking_findings']), 'bloqueio de originalidade resolvido')

print(f'\n{ok} ok, {falhas} falhas')
sys.exit(1 if falhas else 0)
