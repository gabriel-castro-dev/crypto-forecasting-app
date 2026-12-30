// As duas carteiras inventadas do visual final. Os totais saem daqui, e a conta do ano fecha no centavo.
import { itens as grandes, nomes, bolsa, rf, fundo, c2 } from './dados.mjs'

const soma = (l, k) => c2(l.reduce((s, i) => s + (i[k] ?? 0), 0))
const NM = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

/** meses: [colocou, resultado sem proventos, proventos] ou null antes de a carteira existir. */
function montar({ itens, meses, faixas, ...resto }) {
  const total = soma(itens, 'valor'), aplicado = soma(itens, 'aplicado'), res = soma(itens, 'res'), hoje = soma(itens, 'varDia')
  for (const i of itens) { i.peso = (i.valor / total) * 100; i.resPct = i.res === null || !i.aplicado ? null : (i.res / i.aplicado) * 100 }
  const classes = Object.keys(nomes).map((id) => {
    const l = itens.filter((i) => i.classe === id), valor = soma(l, 'valor')
    return { id, nome: nomes[id], itens: l, aplicado: soma(l, 'aplicado'), valor, res: soma(l, 'res'), peso: (valor / total) * 100 }
  }).filter((c) => c.itens.length).sort((a, b) => b.valor - a.valor)
  const cheios = meses.filter(Boolean), t = (k) => c2(cheios.reduce((s, m) => s + m[k], 0))
  let posto = c2(aplicado - t(0))
  const inicio = c2(total - t(0) - t(1))
  let v = inicio
  const ms = meses.map((m, i) => { if (!m) return { mes: NM[i] }; v = c2(v + m[0] + m[1]); posto = c2(posto + m[0]); return { mes: NM[i], posto, colocou: m[0], rendeu: c2(m[1] + m[2]), valor: v } })
  const fora = soma(itens.filter((i) => i.classe === 'fundos'), 'valor'), coberto = c2(total - fora)
  return { ...resto, itens, total, aplicado, res, hoje, hojePct: (hoje / (total - hoje)) * 100, classes, meses: ms,
    ano: { inicio, colocou: t(0), rendeu: c2(t(1) + t(2)), proventos: t(2) }, coberto: Math.round((coberto / total) * 100),
    faixas: faixas.map(([rotulo, ate, a, m, b]) => ({ rotulo, ate, cai: a, meio: m, sobe: b })) }
}

const aberto = { coluna: 'Hoje', frase: 'hoje', mexeu: 'O que mexeu no valor hoje', nota: 'Em reais, até 14:05. Renda fixa e fundos entram quando o valor de hoje sair.', preco: 'Bolsa às 14:05, com cerca de 15 min de atraso. Renda fixa e fundos: valores de 28 e 29/12.', precoCurto: 'Bolsa às 14:05, atraso de 15 min. Resto: 28 e 29/12.' }
const fechado = { coluna: '29/12', frase: 'no último pregão', mexeu: 'O que mexeu no último pregão', nota: 'Em reais, no pregão de 29/12. Renda fixa e fundos não entram aqui.', preco: 'Bolsa no fechamento de ontem, 29/12. Renda fixa e fundos: valores de 28 e 29/12.', precoCurto: 'Bolsa no fechamento de 29/12. Resto: 28 e 29/12.' }

const lci = { cod: 'LCI', classe: 'rf', emissor: 'Banco Litoral' }
const base = {
  itens: grandes,
  meses: [[2000, 1042, 104], [1500, -318, 101], [1500, 1135, 187], [0, 677, 101], [3000, 1504, 142], [1500, -862, 101], [1500, 1718, 101], [0, -246, 214], [2500, 1141, 101], [1500, 1686, 101], [1500, -394, 118], [1500, 1587, 163]],
  faixas: [['1 mês', '01/02', -2160, 590, 2910], ['3 meses', '05/04', -3880, 1720, 6040]],
  cdi: 11048,
  porque: 'ITUB4 puxou para cima; PETR4 e WEGE3 seguraram.', porqueCurto: 'ITUB4 puxou para cima.',
  agora: [
    { classe: 'acoes', cod: 'WEGE3', titulo: 'Você já executou esta ordem?', texto: 'Compra de 20 WEGE3 por até R$ 43,80, preparada em 28/12.', acao: 'Já executei', acao2: 'Ver ordem' },
    { classe: 'rf', dia: '22', mes: 'jan', titulo: 'Sua LCI do Banco Litoral vence em 23 dias', texto: 'Cerca de R$ 8.690 voltam para a sua conta, sem imposto de renda.', acao: 'Ver a LCI' },
    { classe: 'acoes', cod: 'PETR4', titulo: 'PETR4 está oscilando mais que o normal', texto: 'Cerca de 2,6% por dia; o costume é 1,7%. Ela é 5,4% da sua carteira.' },
  ],
  avisos: [
    { classe: 'fiis', cod: 'KNCR11', novo: true, data: 'ontem', titulo: 'KNCR11 anunciou rendimento', texto: 'Você deve receber R$ 63,00 em 14/01.' },
    { classe: 'acoes', cod: 'PETR4', data: 'ontem', titulo: 'Petrobras publicou um fato relevante', texto: 'Ela é 5,4% da sua carteira. Veja o documento na página de PETR4.' },
    { classe: 'fiis', dia: '1º', mes: 'jan', data: '28/12', titulo: 'Regra de imposto muda em 01/01', texto: 'Pode afetar KNCR11 e HGLG11, que somam 13,6% da carteira.' },
  ],
  jornais: [
    { classe: 'acoes', cod: 'PETR4', data: 'ontem', titulo: 'Petróleo cai com previsão de oferta maior em 2027', jornal: 'Diário do Mercado' },
    { classe: 'acoes', cod: 'WEGE3', data: '28/12', titulo: 'WEG amplia fábrica de motores em Santa Catarina', jornal: 'Gazeta Industrial' },
  ],
  novos: 4,
  cair: [['14', 'jan', 'fiis', 'KNCR11', 'rendimento', 'R$ 63,00'], ['15', 'jan', 'fiis', 'HGLG11', 'rendimento', 'R$ 38,50'], ['22', 'jan', 'rf', 'LCI Banco Litoral', 'vencimento, estimado', 'R$ 8.690'], ['29', 'jan', 'acoes', 'ITUB4', 'juros, sem o imposto', 'R$ 29,29']],
  detalhe: lci,
}
// O site público mostra o fechamento anterior; o preço do dia, com atraso, só existe rodando no próprio computador.
export const grande = montar({ ...base, ...fechado })
export const grandeNoDia = montar({ ...base, ...aberto })

export const pequena = montar({
  ...fechado,
  itens: [
    rf('CDB', 'Banco Serrano', '102% do CDI', '18/08/2027', 'em 7 meses', 0.3, 1500, 1561.2),
    rf('CDB', 'Banco Aurora', '105% do CDI', '03/03/2028', 'em 1 ano', 0.2, 1200, 1229.46),
    rf('CDB', 'Vale Verde', null, '20/07/2028', 'em 1 ano', 0.1, 900, 900, 'custo'),
    rf('LCI', 'Banco Litoral', '92% do CDI', '25/01/2027', 'em 26 dias', 0.9, 1800, 1874.35),
    rf('LCA', 'Banco Litoral', '90% do CDI', '14/09/2027', 'em 8 meses', 0.2, 1000, 1021.88),
    rf('LIG', 'Banco Serrano', null, '10/03/2028', 'em 1 ano', 0.1, 800, 800, 'custo'),
    rf('Tesouro Selic 2029', 'Tesouro Nacional', 'Selic + 0,05%', '01/03/2029', 'em 2 anos', 0.1, 700, 718.63),
    bolsa('etfs', 'BOVA11', 'Ibovespa', 23, 138.4, 141.72, 0.21),
    fundo('Litoral Crédito Privado', 'Renda fixa', 1105.33211, 1.7483102, '28/12', 1880, 'cai em 31 dias'),
  ],
  meses: [null, null, [700, 2, 0], [0, 5, 0], [0, 6, 0], [500, 8, 0], [0, 11, 0], [3900, 24, 0], [0, 41, 0], [1200, 38, 0], [4400, -22, 0], [2263.2, 221.34, 0]],
  comecou: 'Sua carteira começou em março.',
  faixas: [['1 mês', '01/02', -118, 72, 262], ['3 meses', '05/04', -196, 188, 571]],
  cdi: 351,
  porque: 'Só o BOVA11 tem preço de bolsa.', porqueCurto: 'Veio do BOVA11.',
  agora: [
    { classe: 'rf', dia: '25', mes: 'jan', titulo: 'Sua LCI do Banco Litoral vence em 26 dias', texto: 'Cerca de R$ 1.889 voltam para a sua conta, sem imposto de renda.', acao: 'Ver a LCI' },
    { classe: 'rf', cod: 'Taxa', titulo: 'Falta a taxa de 2 papéis', texto: 'CDB Vale Verde e LIG Banco Serrano contam pelo valor aplicado até você informar.', acao: 'Informar taxas' },
  ],
  avisos: [], novos: 1,
  cair: [['25', 'jan', 'rf', 'LCI Banco Litoral', 'vencimento, estimado', 'R$ 1.889'], ['18', 'ago', 'rf', 'CDB Banco Serrano', 'vencimento, estimado', 'R$ 1.690'], ['14', 'set', 'rf', 'LCA Banco Litoral', 'vencimento, estimado', 'R$ 1.120']],
})

/** BOVA11 acabou de entrar e ainda não tem fechamento: fica fora do total e do aplicado. */
const novo = { classe: 'etfs', cod: 'BOVA11', nome: 'Ibovespa', qtd: 22, preco: null, aplicado: 2635.6, valor: null, res: null, varDia: null }
export const semPreco = (() => {
  const d = montar({ ...base, ...fechado, itens: grandes.filter((i) => i.cod !== 'BOVA11').map((i) => ({ ...i })) })
  d.itens.push(novo); d.classes.find((c) => c.id === 'etfs').itens.push(novo)
  return { ...d, faixaAviso: 'BOVA11 ainda não tem preço. Os R$ 2.635,60 que você aplicou estão fora do total. O preço chega na manhã depois do próximo pregão.' }
})()
/** A parte de fundos não respondeu: o resto da tela continua. */
export const parcial = (() => {
  const d = montar({ ...base, ...fechado, itens: grandes.filter((i) => i.classe !== 'fundos').map((i) => ({ ...i })) })
  d.classes.push({ id: 'fundos', nome: 'Fundos', falhou: true, itens: [] })
  return { ...d, faixaAviso: 'O total não conta com os seus fundos, que não carregaram agora.' }
})()
