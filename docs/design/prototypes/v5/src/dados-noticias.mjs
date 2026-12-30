// Tela Notícias: um dia de mercado inventado, em cima das duas carteiras do visual final.
// Jornais, manchetes, casas de análise e números são inventados. Nada aqui é notícia de verdade.
const J = ['Diário do Mercado', 'Gazeta Industrial', 'Correio Financeiro', 'Agência Litoral']

export const dia = {
  ibov: { pct: 0.21, pontos: '144.310' }, dolar: { pct: -0.35, valor: 'R$ 5,41' },
  altas: [['MGLU3', 5.29], ['CSNA3', 3.84], ['BRKM5', 3.1], ['COGN3', 2.76]], baixas: [['CVCB3', -4.12], ['RENT3', -3.05], ['VAMO3', -2.48], ['RAIL3', -1.97]],
  quando: 'ontem', legenda: 'Entre as ações mais negociadas, Magazine Luiza teve a maior alta e CVC, a maior queda.',
  data: 'Pregão de terça, 29/12. O resumo de hoje sai depois do fechamento.', curta: 'Pregão de terça, 29/12.',
}
export const semPregao = {
  ibov: { pct: 0.47, pontos: '144.988' }, dolar: { pct: 0.18, valor: 'R$ 5,42' },
  altas: [['PRIO3', 4.37], ['CVCB3', 3.52], ['VAMO3', 2.95], ['CSNA3', 2.41]], baixas: [['MGLU3', -3.68], ['COGN3', -2.27], ['HAPV3', -1.96], ['BRKM5', -1.54]],
  quando: '', legenda: 'Entre as ações mais negociadas, Prio teve a maior alta e Magazine Luiza, a maior queda.', titulo: 'Hoje a bolsa não abre',
  aviso: 'Feriado de Ano-Novo. A bolsa volta na segunda, 04/01, às 10h.', data: 'Os números abaixo são do último pregão, quarta, 30/12.',
  meus: { ITUB4: 0.84, WEGE3: 1.36, PETR4: 0.92, KNCR11: -0.1, HGLG11: 0.31, IVVB11: 0.22, BOVA11: 0.47, AAPL34: -0.58 },
}

export const carteira = [
  { classe: 'acoes', cod: 'PETR4', t: 'Petrobras: venda de participação em campo terrestre', f: 'Fato relevante, CVM', q: 'ontem, 19:40', doc: 1 },
  { classe: 'fiis', cod: 'HGLG11', t: 'HGLG11 aluga galpão em Minas e reduz o espaço vazio', f: J[2], q: 'ontem, 16:12' },
  { classe: 'acoes', cod: 'WEGE3', t: 'WEG amplia fábrica de motores em Santa Catarina', f: J[1], q: '28/12' },
  { classe: 'acoes', cod: 'ITUB4', t: 'Itaú anuncia pagamento de juros sobre capital próprio', f: 'Documento oficial, CVM', q: '28/12', doc: 1 },
]
// "mexe": o que a pessoa tem e costuma sentir o assunto. Sai de uma tabela fixa de assunto para classe, nunca da leitura da manchete.
export const economia = [
  { p: 'Juros', classe: 'rf', t: 'Mercado espera corte de juros só no segundo trimestre', f: J[0], q: 'ontem, 21:40', mexe: 'a sua renda fixa' },
  { p: 'Petróleo', classe: 'acoes', t: 'Petróleo cai com previsão de oferta maior em 2027', f: J[0], q: 'ontem, 18:05', mexe: 'PETR4' },
  { p: 'Guerra', classe: 'nada', t: 'Ataque a navios no Mar Vermelho encarece o frete mundial', f: J[3], q: 'ontem, 22:15' },
  { p: 'Inflação', classe: 'rf', t: 'Prévia da inflação de dezembro fica em 0,38%', f: J[1], q: 'ontem, 09:15', mexe: 'o Tesouro IPCA+ 2035' },
  { p: 'Dólar', classe: 'bdrs', t: 'Dólar recua com menos procura no fim do ano', f: J[2], q: 'ontem, 17:22', mexe: 'AAPL34 e IVVB11' },
  { p: 'EUA', classe: 'etfs', t: 'Banco central dos EUA indica pausa nos juros em janeiro', f: J[3], q: 'ontem, 16:48', mexe: 'IVVB11' },
]
export const analistas = [
  { f: J[0], t: 'Bancos devem crescer menos em 2027, dizem analistas', q: '28/12' },
  { f: J[2], t: 'Corretora Horizonte vê o Ibovespa em 160 mil pontos no fim de 2027', q: 'ontem' },
  { f: J[1], t: 'Casas de análise divergem sobre o preço do minério de ferro', q: 'ontem' },
]
export const regras = [
  { classe: 'fiis', dia: '1º', mes: 'jan', t: 'Regra de imposto muda em 01/01', s: 'Pode afetar KNCR11 e HGLG11.', sp: 'Vale para quem tem FII.' },
  { classe: 'nada', dia: '01', mes: 'mar', t: 'Declaração anual ganha ficha nova', s: 'Pode valer para quem declara.' },
]
/** [dia, mês, classe, código, empresa, tipo, valor por ação antes do imposto, unidade, ter até, pagamento, a pessoa recebe] */
export const proventos = [
  ['14', 'jan', 'fiis', 'KNCR11', 'Kinea Rendimentos', 'Rendimento', '1,05', 'cota', '30/12', '14/01', 'R$ 63,00'],
  ['15', 'jan', 'fiis', 'HGLG11', 'Pátria Log', 'Rendimento', '1,10', 'cota', '30/12', '15/01', 'R$ 38,50'],
  ['29', 'jan', 'acoes', 'ITUB4', 'Itaú Unibanco', 'JCP', '0,1775', 'ação', '30/12', '29/01', 'R$ 29,29'],
  ['18', 'jan', 'acoes', 'VALE3', 'Vale', 'Dividendo', '1,8420', 'ação', '05/01', '18/01'],
  ['22', 'jan', 'acoes', 'TAEE11', 'Taesa', 'Dividendo', '0,6215', 'unit', '07/01', '22/01'],
  ['26', 'fev', 'acoes', 'BBAS3', 'Banco do Brasil', 'JCP', '0,3350', 'ação', '12/01', '26/02'],
  ['15', 'jan', 'fiis', 'MXRF11', 'Maxi Renda', 'Rendimento', '0,10', 'cota', '30/12', '15/01'],
  ['?', '', 'acoes', 'CMIG4', 'Cemig', 'JCP', '0,1190', 'ação', '23/12', 'Sem data'],
]
export const economiaPequena = [
  { p: 'Juros', classe: 'rf', t: economia[0].t, f: J[0], q: 'ontem, 21:40', mexe: 'os seus CDBs, LCI, LCA e Tesouro Selic' },
  { p: 'Bolsa', classe: 'etfs', t: 'Ibovespa fecha em leve alta, puxado por bancos', f: J[2], q: 'ontem, 18:20', s: 'É o índice do BOVA11.' },
  { p: 'Crédito', classe: 'fundos', t: 'Empresas captam menos com dívida em dezembro', f: J[1], q: 'ontem, 11:03', mexe: 'o fundo Litoral Crédito Privado' },
  { p: 'Bancos', classe: 'rf', t: 'Garantia do FGC: o que muda na contribuição dos bancos', f: J[3], q: '28/12', mexe: 'os seus CDBs e a LCI' },
]
