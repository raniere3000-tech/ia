# Originalidade nos cortes (TikTok e Kwai)

Regras pesquisadas em 30/11/2026. As redes mudam: confira de tempos em tempos.

## O que as redes dizem

**TikTok** (programa de recompensas e recomendação no Para Você)

- Não original: vídeo copiado (inclusive com marca d'água de outra rede), reproduzido "com pequenas modificações",
  compilação de vídeos de outras pessoas "sem ideias novas e pessoais", Dueto/Costura, só fotos ou só texto,
  música com direitos tocando por mais de 1 minuto.
- Pequenas modificações (não contam): mudar a velocidade, filtro, texto fixo, figurinhas, pôr logo ou moldura.
- Original: criado, filmado e produzido por você, mostrando sua opinião, conhecimento ou criatividade.
- Recompensas: vídeo com 1 minuto ou mais e 1.000 views no Para Você.

**Kwai** ([central de ajuda](https://www.kwai.com/support/ugc-subsidy/what-is-an-original-video))

- Original = gravado e produzido pelo próprio criador, **com o criador aparecendo**.
- Vídeo com material da internet ou que reproduz obra de outros não é original e fica fora da monetização.
- Conteúdo de terceiros sem autorização é removido. Marca d'água de outra rede derruba aprovação e impulsionamento.

## O que o Studio Clip faz agora

| Peça | O que faz |
| --- | --- |
| `servidor/originalidade.py` | Regras acima + nota de transformação (0–100) e leitura para cada rede |
| Agente 5 (editor) | Coloca a **voz do canal** (abertura com contexto + fechamento com opinião e pergunta) com o som original abaixado, e o **rosto do criador** num canto |
| Agente 4 (diretor) | Mede a originalidade de cada corte, mostra o que contou, o que não conta e o que falta; se você exigir, não aprova abaixo do nível escolhido e pede o comentário ao editor |
| Site, aba Agentes → 1 · Cortes | Liga/desliga, escolhe voz, volume do original, posição/tamanho do rosto e o nível exigido; cada corte mostra o selo |

Pontos: sua voz gravada 40 · comentário narrado pela IA 30 · sua reação gravada para o corte 30 · rosto repetido em todos 8 ·
montagem com 2+ momentos 20 · tradução para português 8. Forte ≥ 50, médio ≥ 25.

Zoom, espelhar, acelerar, filtro, moldura, logo, desfoque de fundo e legenda **não somam ponto**. Truques para driblar a
detecção de cópia (espelhar, mudar o tom da voz, cortar a borda) não foram implementados de propósito: não deixam o vídeo
original e podem derrubar a conta.

## Arquivos que você coloca no servidor

Pasta `originalidade/` dentro da pasta de dados do servidor:

- `vozes/<código do corte>.m4a` (ou .wav/.mp3): a sua voz comentando aquele corte. Substitui a voz da IA e vale mais.
- `rostos/<código do corte>.mp4`: a sua reação àquele corte. É o que mais aproxima do que o Kwai chama de original.
- `rosto.mp4`: um vídeo seu que entra em todos os cortes. Conta pouco, porque não é reação ao momento.

## Limites honestos

- Nenhuma edição automática garante a aprovação: a decisão final é da revisão de cada rede.
- No Kwai, cortes de outros canais continuam fora do programa de originais, mesmo com voz e rosto. O caminho é o seu
  vídeo ser a parte principal e o corte entrar como apoio.
- Continua valendo: só material próprio ou com autorização do dono, com crédito.

## Animações (acabamento, não originalidade)

`servidor/animacoes.py` anima o corte acompanhando o conteúdo: entrada com zoom (0,6 s), soco de zoom + tremor nos picos de
som (até 5, um a cada 4 s), clarão quando a montagem pula para outro momento e barra de progresso na cor de destaque.
Configuração em Agentes → 1 · Cortes → Animações. Os filtros de cor/grão/moldura continuam nos 12 estilos visuais
(`visual_presets.py`). Animação e filtro aparecem no selo como "não conta": melhoram acabamento e retenção, mas pelas
regras do TikTok não tornam o vídeo original.
