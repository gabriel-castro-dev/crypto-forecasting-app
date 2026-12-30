/**
 * Nome dos ativos da B3 como as pessoas falam. A bolsa informa "BCO BRASIL S.A." e, em BDR, só o
 * próprio código. Os mais conhecidos vêm desta lista; o resto sai do nome da B3, sem a parte jurídica.
 * A chave são as quatro letras do código, que valem para todas as ações da empresa.
 */
const KNOWN: Record<string, string> = {
  AAPL: 'Apple', ALOS: 'Allos', AMZO: 'Amazon', ASAI: 'Assaí', B3SA: 'B3', BBAS: 'Banco do Brasil', BBDC: 'Bradesco', BBSE: 'BB Seguridade',
  BPAC: 'BTG Pactual', CEAB: 'C&A', CMIG: 'Cemig', CMIN: 'CSN Mineração', CPLE: 'Copel', CSMG: 'Copasa', CSNA: 'CSN', CXSE: 'Caixa Seguridade', EGIE: 'Engie Brasil',
  GOGL: 'Alphabet (Google)', HAPV: 'Hapvida', INBR: 'Inter', ITSA: 'Itaúsa', ITUB: 'Itaú Unibanco', M1TA: 'Meta (Facebook)', MELI: 'Mercado Livre', MGLU: 'Magazine Luiza',
  MSFT: 'Microsoft', MULT: 'Multiplan', MUTC: 'Micron', NVDC: 'Nvidia', PETR: 'Petrobras', RADL: 'Raia Drogasil', RAIZ: 'Raízen', RDOR: 'Rede D’Or', RENT: 'Localiza', ROXO: 'Nubank',
  SANB: 'Santander Brasil', SAPR: 'Sanepar', SBSP: 'Sabesp', TAEE: 'Taesa', TSLA: 'Tesla', TSMC: 'TSMC', USIM: 'Usiminas', VAMO: 'Vamos', VIVT: 'Vivo (Telefônica Brasil)',
}

const WORDS: Record<string, string> = {
  BCO: 'Banco', CIA: 'Companhia', SAO: 'São', PARTICIPACOES: 'Participações', CONSTRUCOES: 'Construções', EDUCACAO: 'Educação', LOGISTICA: 'Logística', ENERGETICA: 'Energética',
  SIDERURGICA: 'Siderúrgica', METALURGICA: 'Metalúrgica', COSMETICOS: 'Cosméticos', AGRICOLA: 'Agrícola', SAUDE: 'Saúde', IMOBILIARIOS: 'Imobiliários', GAS: 'Gás',
  ISHARES: 'iShares', ISHARE: 'iShares',
}
const SMALL_WORDS = new Set(['de', 'da', 'do', 'das', 'dos', 'e', 'em'])
const COMPANY_ENDING = /[\s,]+S[./]?\s?A\.?(?=$|[\s-])/gi

/** `null` quando a B3 só repete o código. */
export function assetName(symbol: string, given: string | null | undefined): string | null {
  if (given && given !== given.toUpperCase()) return given
  const known = KNOWN[symbol.slice(0, 4)]
  // Fundo pode ter as mesmas letras de uma empresa.
  if (known && !given?.startsWith('FII ')) return known
  if (!given || given === symbol) return null
  const name = given.replace(COMPANY_ENDING, '').trim()
  // ETF e FII trazem siglas de quatro letras: "ISHARES BOVA", "FII BTLG".
  const longestAcronym = symbol.endsWith('11') ? 4 : 3
  return name.split(/\s+/).map((word, i) => {
    const lower = word.toLowerCase()
    if (WORDS[word]) return WORDS[word]
    if (i && SMALL_WORDS.has(lower)) return lower
    return word.length <= longestAcronym || /\d/.test(word) ? word : lower.charAt(0).toUpperCase() + lower.slice(1)
  }).join(' ')
}

const plain = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()

/** O que perguntar à API: o que a pessoa escreveu e, se for o nome comum de uma empresa, o código dela. */
export function searchTerms(query: string, limit = 3): string[] {
  const wanted = plain(query)
  if (wanted.length < 3) return [query]
  const roots = Object.entries(KNOWN).filter(([, name]) => plain(name).split(/[\s(]+/).some((_, i, words) => words.slice(i).join(' ').startsWith(wanted))).map(([root]) => root)
  return [...new Set([...roots.slice(0, limit), query])]
}
