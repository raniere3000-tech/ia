"""Liberar mesmo assim: trecho repetido (ou outra restrição de direitos) não deixa o pacote sem saída.
Cobre o caminho da API (coordenador._decidir_pacote), não só o botão.

Rodar: cd servidor && python3 testes/teste_liberar_mesmo_assim.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix='ec-lib-'))
os.environ.update(DADOS=str(TMP / 'dados'), BANCO_ARQ=str(TMP / 'dados' / 'database' / 'studio.sqlite'), CHAVE_MESTRA_ARQ=str(TMP / 'chave'),
                  COORDENADOR_SEM_VIGIA='1', ESTEIRA_COMPLETA='0')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import banco as db  # noqa: E402
import agente as ag  # noqa: E402
import coordenador as co  # noqa: E402
import postagem as pg  # noqa: E402

falhas = 0


def confere(c, nome):
    global falhas
    print(('ok    ' if c else 'FALHA ') + nome)
    falhas += 0 if c else 1


db.migrar()
arq = pg.VIDEOS / 'novo.mp4'
arq.parent.mkdir(parents=True, exist_ok=True)
arq.write_bytes(b'x' * 100)
BASE = dict(gancho='', hashtags=['#a'], motivo='m', nota=80, post='', origem='VID1', origem_titulo='', canal='', canal_nome='', variacoes=[],
            fala='site', tamanho=1, email=False, tipo='corte', direitos={}, qa={})
ag._mudar(lambda e: e['cortes'].extend([
    dict(BASE, id='velho', titulo='A física de líquidos', video='velho', chave='velho', criado=1, hash='h1', ini=0, fim=30, status='postado'),
    dict(BASE, id='novo', titulo='Outro corte', video='novo', chave='novo', criado=2, hash='h2', ini=5, fim=35, status='pronto')]))
c = next(x for x in ag.estado()['cortes'] if x['id'] == 'novo')
conf = ag.conferir(c)
confere(any('já saiu' in b for b in conf['bloqueios']) and conf['liberavel'], 'trecho repetido bloqueia, mas é liberável')

ITENS = [{'item': 'diretor', 'ok': True, 'detalhe': 'ok'}, {'item': 'direitos', 'ok': False, 'liberavel': True, 'detalhe': conf['bloqueios'][0]}]
aid = 'a1'
db.executar('INSERT INTO coordenador_aprovacoes (id, ordem_id, tarefa_id, origem, referencia, video_sha256, thumbnail_sha256, pacote_hash, relatorio, decisao, por, criado, decidido) '
            'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)', aid, None, None, 'corte', 'novo', 's' * 64, None, 'ph', co._j({'itens': ITENS, 'titulo': 'Outro corte'}), 'pendente', None, 1, None)


def decidir(d):
    try:
        return co.decidir(aid, dict({'decisao': 'aprovar', 'pacote_hash': 'ph'}, **d), 'teste'), None
    except co.ErroCoord as e:
        return None, e


r, e = decidir({})
confere(e is not None and e.status == 409 and 'já saiu' in str(e), 'sem confirmar, continua barrado (409) e diz o motivo')
r, e = decidir({'liberar_mesmo_assim': True})
confere(e is None and r['aprovacao']['decisao'] == 'aprovado', 'com "liberar mesmo assim" a API libera')
it = next(i for i in r['aprovacao']['relatorio']['itens'] if i['item'] == 'direitos')
confere(it['ok'] and it['aceito_por'] == 'teste' and it['manual'] and 'já saiu' in it['motivo_original'], 'item fica registrado como liberação manual, com o motivo original')
c = next(x for x in ag.estado()['cortes'] if x['id'] == 'novo')
confere(c['liberacao_manual']['quem'] == 'teste' and c['liberacao_manual']['hash'] == 'h2', 'o corte guarda a liberação manual presa ao arquivo')
conf = ag.conferir(c)
confere(not conf['bloqueios'] and conf['liberado_manual'], 'o Agente 2 não barra mais este corte (restrição vira aviso)')
ev = [x for x in db.todos("SELECT * FROM coordenador_eventos") if 'liberado_mesmo_assim' in (x.get('evento_json') or x.get('evento') or '')]
confere(len(ev) == 1, 'evento "liberação manual" registrado no histórico')
ag._mudar(lambda e2: [x.update(hash='mudou') for x in e2['cortes'] if x['id'] == 'novo'])
confere(ag.conferir(next(x for x in ag.estado()['cortes'] if x['id'] == 'novo'))['bloqueios'], 'se o arquivo mudar, a liberação manual cai')
# restrição técnica nunca é liberada
ag._mudar(lambda e2: [x.update(hash='h2', qa={'erros': ['sem áudio']}) for x in e2['cortes'] if x['id'] == 'novo'])
try:
    ag.liberar_manual('novo', 'teste')
    confere(False, 'problema técnico não pode ser liberado')
except ag.ErroAgente:
    confere(True, 'problema técnico não pode ser liberado')
print('FALHAS:', falhas)
sys.exit(1 if falhas else 0)
