/** Nomes legíveis dos pares mais comuns (fallback: só o símbolo). */
export const SYMBOL_NAMES: Record<string, string> = {
  BTCUSDT: 'Bitcoin / Tether',
  ETHUSDT: 'Ethereum / Tether',
  SOLUSDT: 'Solana / Tether',
  XRPUSDT: 'XRP / Tether',
  BNBUSDT: 'BNB / Tether',
  DOGEUSDT: 'Dogecoin / Tether',
  ADAUSDT: 'Cardano / Tether',
  LINKUSDT: 'Chainlink / Tether',
  PEPEUSDT: 'Pepe / Tether',
  AVAXUSDT: 'Avalanche / Tether',
  TRXUSDT: 'TRON / Tether',
  SUIUSDT: 'Sui / Tether',
  LTCUSDT: 'Litecoin / Tether',
  DOTUSDT: 'Polkadot / Tether',
  BCHUSDT: 'Bitcoin Cash / Tether',
  NEARUSDT: 'NEAR / Tether',
  SHIBUSDT: 'Shiba Inu / Tether',
  TONUSDT: 'Toncoin / Tether',
  UNIUSDT: 'Uniswap / Tether',
  AAVEUSDT: 'Aave / Tether',
  HBARUSDT: 'Hedera / Tether',
  XLMUSDT: 'Stellar / Tether',
  WLDUSDT: 'Worldcoin / Tether',
  ENAUSDT: 'Ethena / Tether',
  FETUSDT: 'Fetch.ai / Tether',
}

export function symbolName(symbol: string): string | undefined {
  return SYMBOL_NAMES[symbol]
}

/** Ativo base de um par USDT ("BTCUSDT" → "BTC"). */
export function baseAsset(symbol: string): string {
  return symbol.endsWith('USDT') ? symbol.slice(0, -4) : symbol
}
