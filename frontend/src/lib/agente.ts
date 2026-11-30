// Cliente dos agentes que rodam no servidor (celular/PC): agente de cortes e agente de postagem.
import type { Rede } from './agenda';
import { cabAuth } from './api';

/** Camada de originalidade (regras do TikTok e do Kwai): comentário do canal e rosto do criador. */
export type Originalidade = {ligado:boolean;comentario:boolean;rosto:boolean;exigir:'nao'|'medio'|'forte';voz:string;posicao:'sup_esq'|'sup_dir'|'inf_esq'|'inf_dir';largura:number;volume_original:number};
/** Animações ligadas ao conteúdo: entrada com zoom, soco + tremor nos picos de som, clarão nas emendas, barra de progresso. */
export type Animacao = {ligado:boolean;entrada:boolean;impacto:number;flash:boolean;barra:boolean};
export type SeloOriginalidade = {pontos:number;nivel:'fraco'|'medio'|'forte';contou:string[];nao_conta:string[];falta:string[];momentos:number;
  redes:Record<'tiktok'|'kwai',{leitura:'provavel'|'risco'|'nao';texto:string;avisos:string[]}>};
export type Template = {legenda:'destaque'|'simples'|'caixa'|'nenhuma';cor:string;cor_destaque:string;maiusculas:boolean;tamanho:'pequeno'|'medio'|'grande';legenda_pos:'baixo'|'meio';enquadramento:'desfoque'|'cortar';zoom:number;gancho:boolean;gancho_pos:'topo'|'alto';tarja_topo:string;tarja_base:string;cor_tarja:string;cor_tarja_texto:string;qualidade:number};
export type Faixa = {dia:number;hora:string};
export type ConfigAgente = {
  cortes:{ligado:boolean;nichos:string[];temas:string[];temas_outros:boolean;proibidos:string[];min_views:number;idioma:string;regiao:string;por_semana:number;por_video:number;por_analise?:number;priorizar_legendas?:boolean;so_com_legenda?:boolean;dur_min:number;dur_max:number;nota_min:number;video_min:number;video_max:number;dias_video:number;hora_ini:number;hora_fim:number;template:Template;variar:string[];modelos:string[];estilos?:string[];modo?:string;perfil?:string;aprender:boolean;exigir_aprovacao?:boolean;busca_auto?:boolean;busca_horas?:number;busca_max?:number;originalidade?:Originalidade;animacao?:Animacao};
  postagem:{ligado:boolean;redes:Rede[];faixas:Faixa[];youtube_privacidade:string;tiktok_modo:string;antecedencia:number};
  email:{para:string;de:string;smtp:string;porta:number;anexar:boolean;avisos:Record<string,boolean>};
  whatsapp:{ligado:boolean;numero:string;avisos:Record<string,boolean>};
  orcamento:{teto:number;dolar:number;preco_texto:number;preco_audio:number;preco_saida:number};
  chaves_uso:{cortes:Uso;camera:Uso;roteiro:Uso;voz:Uso;imagens:Uso;reserva:boolean};
};
export type Uso='gratis'|'paga';
export type Canal = {id:string;nome:string;status:'sugerido'|'aprovado'|'recusado';motivo:string;nicho:string;media:number;videos:number;inscritos:number;exemplo:string;comercial?:boolean|null;restricoes?:string;origem_aut?:string;ficha?:FichaCanal};
export type FichaCanal={fonte:string;buscado_em:number;filtros:Record<string,string|number>;videos:{titulo:string;url:string;views:number;publicado:string}[];medido:{media_views:number;videos_na_semana:number;maior_views:number};estimado:{views_por_dia_do_melhor:number|null};nao_verificado:string[];justificativa:string;risco:string};
export type CorteAgente = {id:string;video:string;titulo:string;gancho:string;hashtags:string[];motivo:string;nota:number;ini:number;fim:number;criado:number;status:'pronto'|'reprovado'|'agendado'|'postado'|'descartado';aprovado_voce?:number;qa?:{diretor?:{veredito:string;motivos:string[];tentativas:number;t?:number};originalidade?:SeloOriginalidade|null}&Record<string,unknown>;post:string;quando?:number;origem:string;origem_titulo:string;canal_nome:string;variacoes:string[];fala:string;tamanho:number;email:boolean;links?:Record<string,string>;erros?:Record<string,string>;views?:number|null;tipo?:'agente'|'manual';modelo?:string;modelo_nome?:string;espera?:boolean;conferencia?:{bloqueios:string[];avisos:string[];liberaveis?:string[];liberavel?:boolean}|null;liberacao?:{t:number;restricoes:string[]};metricas?:Record<string,Medida>};
export type Medida = {views:number|null;curtidas:number|null;comentarios:number|null};
export type SomaRede = {n:number;views:number;com_views:number;curtidas:number;comentarios:number;com_eng:number};
export type Desempenho = {
  modelos:{id:string;nome:string;ativo:boolean;cortes:number;postados:number;manuais:number;redes:Record<string,SomaRede>}[];
  sem_modelo:{cortes:number;postados:number;manuais:number}; chances:Record<string,number>; pesos:Record<string,Record<string,number>>; definidos:string[];
  filas:Record<string,{fila:number;postados:number;erros:number;manual:number;ultimo_erro:string}>; canais:Record<string,{n:number;views:number}>; medidos:number; indisponivel:string;
};
export type BuscaCanais={ligada:boolean;horas:number;max:number;ultima:number|null;ultima_ok:number|null;achados:number|null|undefined;proxima:number|null;erro:string};
export type VisaoAgente = {
  config:ConfigAgente; chaves:{gemini:boolean;gemini_pago?:boolean;youtube:boolean;email_senha:boolean;pexels?:boolean;pixabay?:boolean;callmebot?:boolean}; whatsapp_ponte?:boolean; canais:Canal[]; cortes:CorteAgente[];
  log:{t:number;tipo:string;texto:string}[]; gasto:{reais:number;chamadas:number}; semana:number; busca?:BuscaCanais; horarios:Record<string,{n:number;views:number}>;
  modelos:{id:string;nome:string;layout:string;formato:string}[]; ativos:string[]; desempenho:Desempenho;
  atual:{etapa:string;pct:number;ocupado:boolean}; opcoes:{idiomas:Record<string,string>;paises:Record<string,string>;nichos:string[];proibidos:string[];variacoes:Record<string,string>;motivos:string[]}; ffmpeg:boolean; agora:number;
};
type Parcial<T> = {[K in keyof T]?:T[K] extends (infer _U)[]?T[K]:T[K] extends object?Parcial<T[K]>:T[K]};

type Cfg = {servidor:string;servidorToken:string};
async function chamar<T=VisaoAgente>(cfg:Cfg,metodo:string,caminho:string,corpo?:unknown):Promise<T>{
  if(!cfg.servidor) throw new Error('Ligue o servidor primeiro (Chaves e ajustes > Cortes direto pelo link).');
  const h:Record<string,string>={}; Object.assign(h,cabAuth(cfg.servidorToken));
  if(corpo!==undefined) h['Content-Type']='application/json';
  let r:Response;
  try{ r=await fetch(cfg.servidor+caminho,{method:metodo,headers:h,body:corpo!==undefined?JSON.stringify(corpo):undefined}); }
  catch{ throw new Error('Não consegui falar com o servidor. Ele está aberto? (No celular: bash iniciar-termux.sh link)'); }
  const j=await r.json().catch(()=>({}));
  if(r.status===404) throw new Error('O servidor está em uma versão antiga, sem os agentes. No celular, rode "git pull" na pasta do projeto e inicie o servidor de novo.');
  if(!r.ok) throw new Error(j.detail||`O servidor respondeu com erro ${r.status}.`);
  return j as T;
}

export const verAgente=(c:Cfg)=>chamar(c,'GET','/agente');
export const salvarAgente=(c:Cfg,parte:Parcial<ConfigAgente>)=>chamar(c,'POST','/agente/config',parte);
export const salvarChaves=(c:Cfg,chaves:{gemini?:string;gemini_pago?:string;youtube?:string;email_senha?:string;pexels?:string;pixabay?:string;callmebot?:string})=>chamar(c,'POST','/agente/chaves',chaves);
export const acaoCanal=(c:Cfg,d:{acao:'aprovar'|'recusar'|'remover'|'adicionar'|'editar';id?:string;link?:string;motivo?:string;comercial?:boolean|null;restricoes?:string;origem_aut?:string})=>chamar(c,'POST','/agente/canais',d);
export const rodarAgente=(c:Cfg,oque:'buscar'|'cortar'|'postar'|'link'|'tema',link?:string)=>chamar<{ok:boolean;job?:string}>(c,'POST','/agente/rodar',{oque,link});
/** Você define os pesos de uma rede à mão, ou zera tudo para voltar às chances iguais. */
export const salvarPesos=(c:Cfg,d:{rede?:string;pesos?:Record<string,number>;zerar?:boolean})=>chamar(c,'POST','/agente/pesos',d);
export const aprenderAgora=(c:Cfg)=>chamar<VisaoAgente&{redes:string[]}>(c,'POST','/agente/aprender',{});
export type CorteManual = {video:string;titulo:string;legenda:string;hashtags:string[];modelo:string;destino:'pronto'|'fila';direitos:{origem:string;nota:string};gancho?:string;nota?:number;origem_titulo?:string};
/** Corte editado à mão entra na fila do Agente de Postagem (ou fica guardado como pronto). */
export const enviarCorteManual=(c:Cfg,d:CorteManual)=>chamar<{id:string;corte:CorteAgente}>(c,'POST','/agente/cortes/manual',d);
export const pararAgente=(c:Cfg)=>chamar(c,'POST','/agente/parar',{});
export const testarWhatsapp=(c:Cfg)=>chamar<{ok:boolean}>(c,'POST','/agente/whatsapp/teste',{});
export const testarEmail=(c:Cfg)=>chamar<{ok:boolean}>(c,'POST','/agente/email/teste',{});
export const acaoCorte=(c:Cfg,id:string,acao:'descartar'|'agendar'|'liberar'|'email')=>chamar(c,'POST',`/agente/cortes/${id}/${acao}`,{});
/** Traz o arquivo do corte para o navegador (para ver ou baixar). */
export async function videoDoCorte(c:Cfg,id:string):Promise<Blob>{
  const h:Record<string,string>={}; Object.assign(h,cabAuth(c.servidorToken));
  const r=await fetch(`${c.servidor}/agente/cortes/${id}/video`,{headers:h}).catch(()=>null);
  if(!r||!r.ok) throw new Error('Não consegui trazer o vídeo do servidor.');
  return r.blob();
}

export const DIAS=['Segunda','Terça','Quarta','Quinta','Sexta','Sábado','Domingo'];
export const MOTIVOS:Record<string,string>={meu:'O canal é meu',autorizado:'O dono me autorizou',regra:'O canal tem regra pública que permite cortes'};
