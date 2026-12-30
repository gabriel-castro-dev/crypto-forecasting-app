// Carteira inventada. Todos os totais das telas saem daqui, para os números sempre baterem.
export const c2 = (n) => Math.round(n * 100) / 100
export const bolsa = (classe, cod, nome, qtd, medio, preco, dia) => {
  const valor = c2(qtd * preco)
  return { classe, cod, nome, qtd, medio, preco, dia, aplicado: c2(qtd * medio), valor, res: c2(valor - qtd * medio), varDia: c2(valor - valor / (1 + dia / 100)) }
}
export const rf = (cod, emissor, taxa, vence, falta, passou, aplicado, valor, basis = 'ok') => ({
  classe: 'rf', cod, nome: emissor, taxa, vence, falta, passou, aplicado, valor, res: basis === 'custo' ? null : c2(valor - aplicado), varDia: null, basis,
})
export const fundo = (cod, nome, cotas, cota, dataCota, aplicado, resgate) => {
  const valor = c2(cotas * cota), res = c2(valor - aplicado)
  return { classe: 'fundos', cod, nome, cotas, cota, dataCota, aplicado, valor, res, ir: res > 0 ? c2(res * 0.15) : 0, resgate, varDia: null }
}

export const itens = [
  rf('CDB', 'Banco Serrano', '110% do CDI', '14/06/2027', 'em 5 meses', 0.82, 11000, 13486.2),
  rf('LCI', 'Banco Litoral', '94% do CDI', '22/01/2027', 'em 23 dias', 0.96, 8000, 8641.77),
  rf('Tesouro IPCA+ 2035', 'Tesouro Nacional', 'IPCA + 6,12%', '15/05/2035', 'em 8 anos', 0.12, 5600, 6248.9),
  rf('LIG', 'Banco Serrano', null, '10/03/2028', 'em 1 ano', 0.41, 5000, 5000, 'custo'),
  fundo('Litoral Crédito Privado', 'Renda fixa', 3812.40712, 1.7483102, '29/12', 6000, 'cai em 31 dias'),
  fundo('Serra Azul Multimercado', 'Multimercado', 2105.11843, 2.4139077, '28/12', 5200, 'cai em 15 dias'),
  bolsa('acoes', 'ITUB4', 'Itaú Unibanco', 200, 24.9, 38.42, 1.92),
  bolsa('acoes', 'WEGE3', 'WEG', 120, 36.2, 44.15, -0.62),
  bolsa('acoes', 'PETR4', 'Petrobras', 150, 34.72, 31.08, -1.14),
  bolsa('etfs', 'IVVB11', 'S&P 500 em reais', 14, 331.2, 418.6, 0.48),
  bolsa('etfs', 'BOVA11', 'Ibovespa', 22, 119.8, 141.72, 0.21),
  bolsa('fiis', 'KNCR11', 'Kinea Rendimentos', 60, 99.9, 104.3, 0.06),
  bolsa('fiis', 'HGLG11', 'Pátria Log', 35, 162.1, 157.48, -0.28),
  bolsa('bdrs', 'AAPL34', 'Apple', 40, 55.4, 71.36, 0.91),
]
const soma = (l, k) => c2(l.reduce((s, i) => s + (i[k] ?? 0), 0))
export const total = soma(itens, 'valor')
export const resTotal = soma(itens, 'res')
export const aplicadoTotal = soma(itens, 'aplicado')
export const hoje = soma(itens, 'varDia')
itens.forEach((i) => { i.peso = (i.valor / total) * 100; i.resPct = i.res === null ? null : (i.res / i.aplicado) * 100 })

export const nomes = { rf: 'Renda fixa', fundos: 'Fundos', acoes: 'Ações', etfs: 'ETFs', fiis: 'FIIs', bdrs: 'BDRs' }
export const classes = Object.keys(nomes).map((id) => {
  const l = itens.filter((i) => i.classe === id)
  const aplicado = soma(l, 'aplicado'), valor = soma(l, 'valor'), res = soma(l, 'res')
  return { id, nome: nomes[id], itens: l, aplicado, valor, res, resPct: (res / aplicado) * 100, peso: (valor / total) * 100, dia: l.some((i) => i.varDia !== null) ? soma(l, 'varDia') : null }
})

const M = [['jan', 2000, 1042], ['fev', 1500, -318], ['mar', 1500, 1135], ['abr', 0, 677], ['mai', 3000, 1504], ['jun', 1500, -862], ['jul', 1500, 1718], ['ago', 0, -246], ['set', 2500, 1141], ['out', 1500, 1686], ['nov', 1500, -394], ['dez', 1500, 1587]]
export const ano = { colocou: M.reduce((s, m) => s + m[1], 0), rendeu: M.reduce((s, m) => s + m[2], 0), cdi: 10312 }
export const inicio = total - ano.colocou - ano.rendeu
let v = inicio, a = aplicadoTotal - ano.colocou
export const inicioAplicado = a
export const meses = M.map(([mes, colocou, rendeu]) => { const abriu = v; v += colocou + rendeu; a += colocou; return { mes, abriu, colocou, rendeu, valor: v, aplicado: a } })

// Faixa provável: em 8 de cada 10 casos termina entre min e max. Sem contar novos aportes.
const faixa = (rotulo, dia, slot, b, m, c) => ({ rotulo, dia, slot, min: total * (1 + b / 100), meio: total * (1 + m / 100), max: total * (1 + c / 100), pMin: b, pMeio: m, pMax: c })
export const proj = [faixa('1 mês', '30 jan', 1, -2.9, 0.8, 3.9), faixa('3 meses', '30 mar', 3, -5.2, 2.3, 8.1)]
export const cobertura = Math.round((itens.filter((i) => i.classe !== 'fundos' && i.basis !== 'custo').reduce((s, i) => s + i.valor, 0) / total) * 100)

export const avisos = [
  { tipo: 'Ordem', icone: 'clipboard-text', pede: true, novo: true, data: 'hoje, 09:12', titulo: 'Você já executou esta ordem?', texto: 'Compra de 20 WEGE3 por até R$ 43,80, preparada em 28/12.', acao: 'Já executei', acao2: 'Ver ordem' },
  { tipo: 'Vencimento', icone: 'calendar-blank', pede: true, novo: true, data: 'hoje, 08:00', dia: '22', mes: 'jan', titulo: 'Sua LCI do Banco Litoral vence em 23 dias', texto: 'Cerca de R$ 8.690 voltam para a sua conta em 22/01, sem imposto de renda.', acao: 'Ver a LCI' },
  { tipo: 'Risco', icone: 'pulse', novo: true, data: 'hoje, 07:30', cod: 'PETR4', titulo: 'PETR4 está oscilando mais que o normal', texto: 'Cerca de 2,6% por dia; o costume é 1,7%. Ela é 5,4% da sua carteira.' },
  { tipo: 'Notícia', icone: 'newspaper', novo: false, data: 'ontem, 18:40', cod: 'PETR4', titulo: 'Petróleo cai com previsão de oferta maior', texto: 'Diário do Mercado. Cita a Petrobras, 5,4% da sua carteira.' },
  { tipo: 'Provento', icone: 'coins', novo: false, data: '28/12', dia: '14', mes: 'jan', cod: 'KNCR11', titulo: 'KNCR11 vai pagar R$ 63,00 a você', texto: 'R$ 1,05 por cota, em 14/01. Isento de imposto de renda.' },
  { tipo: 'Provento', icone: 'coins', novo: false, data: '28/12', dia: '29', mes: 'jan', cod: 'ITUB4', titulo: 'ITUB4 vai pagar R$ 29,29 a você', texto: 'Juros sobre capital próprio, em 29/01, já sem o imposto.' },
  { tipo: 'Imposto', icone: 'scales', novo: false, data: '22/12', dia: '1º', mes: 'jan', titulo: 'Regra de imposto para FIIs muda em 01/01', texto: 'Pode afetar KNCR11 e HGLG11, que somam 13,6% da carteira.' },
]
export const novos = avisos.filter((x) => x.novo).length
