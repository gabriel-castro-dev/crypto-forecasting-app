"""Names used by the Excel reports of "Área do Investidor", the B3 site for investors.

Everything that depends on how B3 writes the files is here, so that a change there is a
change in this file only. B3 does not publish the format. It was taken from public code
that reads these files, and it STILL HAS TO BE CHECKED AGAINST A REAL FILE:

- https://github.com/henriquecorrea27/carteira-b3/blob/main/backend/tests/fixtures/b3/README.md
- https://github.com/bducraux/ia-invest/blob/main/extractors/b3_movimentacao_xlsx.py
- https://github.com/tbc174/tickerlab/blob/main/scripts/gerar_planilhas_de_exemplo.py
- https://github.com/knuppe/treasury/tree/main/crates/treasury-core/src/import/b3
- https://github.com/lralles/b3-portfolio-manager/tree/main/src/ingestion

Names are compared without accents, case or repeated spaces, and unknown columns are
ignored. Write them here in lower case and without accents.
"""

import re
import unicodedata

from app.portfolio.models import TransactionKind

# Movimentação: uma aba, uma linha por movimento.
DIRECTION = "entrada/saida"
DATE = "data"
MOVEMENT = "movimentacao"
PRODUCT = "produto"
QUANTITY = "quantidade"
UNIT_PRICE = "preco unitario"
TOTAL = "valor da operacao"
MOVEMENTS_COLUMNS = {DIRECTION, DATE, MOVEMENT, PRODUCT, QUANTITY, UNIT_PRICE, TOTAL}

# Posição: uma aba por tipo de ativo. Renda fixa e Tesouro não têm código de negociação.
SYMBOL = "codigo de negociacao"
CLOSING_PRICE = "preco de fechamento"
POSITION_COLUMNS = {SYMBOL, QUANTITY, CLOSING_PRICE}

# Negociação: outro relatório da mesma área, fácil de baixar por engano.
TRADES_COLUMNS = {"data do negocio", "tipo de movimentacao", SYMBOL}

CREDIT = "credito"
DEBIT = "debito"

# Compra e venda aparecem na liquidação, com a data dela (D+2) e somadas por dia.
SETTLEMENT = "transferencia - liquidacao"

# Movimentos de entrada que viram lançamento.
CREDITS = {
    "dividendo": TransactionKind.DIVIDEND,
    "juros sobre capital proprio": TransactionKind.JCP,
    "rendimento": TransactionKind.INCOME,
    "amortizacao": TransactionKind.AMORTIZATION,
    "restituicao de capital": TransactionKind.AMORTIZATION,
    # Provento de ação emprestada, pago por quem tomou o empréstimo.
    "reembolso": TransactionKind.REIMBURSEMENT,
    "bonificacao em ativos": TransactionKind.BONUS,
    "desdobro": TransactionKind.SPLIT,
    "grupamento": TransactionKind.REVERSE_SPLIT,
    # Dinheiro da venda da fração que sobra de um evento.
    "leilao de fracao": TransactionKind.SELL,
}

# Movimentos que não mudam a carteira ou repetem outro.
IRRELEVANT = {
    "atualizacao",
    "transferencia",
    "emprestimo",
    "fracao em ativos",  # a saída da fração; o dinheiro vem em "leilão de fração"
    "compra",  # repete a liquidação
    "venda",
    "compra / venda",
    "direito de subscricao",
    "direitos de subscricao - exercido",
    "direitos de subscricao - nao exercido",
    "cessao de direitos",
    "cessao de direitos - solicitada",
    "solicitacao de subscricao",
    "recibo de subscricao",
}
# Provento que só mudou de corretora: "Dividendo - Transferido".
TRANSFERRED_SUFFIX = " - transferido"

# "PETR4 - PETROLEO BRASILEIRO S.A."; o fracionário traz um F no fim (PETR4F).
_SYMBOL = re.compile(r"([A-Z0-9]{4}\d{1,2})F?")
# Direitos (1, 2, 12) e recibos (9, 10, 13 a 17) de subscrição não são posição.
_SUBSCRIPTION_SUFFIXES = {1, 2, 9, 10, 12, 13, 14, 15, 16, 17}

# Códigos que mudaram sem mudar a quantidade. São só sugestão: a pessoa confirma.
# https://borainvestir.b3.com.br/noticias/empresas/eletrobras-muda-nome-para-axia-energia-3-anos-apos-privatizacao-confira-novo-ticker/
# https://riconnect.rico.com.vc/analises/mudancas-de-ticker-na-b3/
RENAMED = {
    "ELET3": "AXIA3",
    "ELET5": "AXIA5",
    "ELET6": "AXIA6",
    "EMBR3": "EMBJ3",
    "CCRO3": "MOTV3",
    "TRPL3": "ISAE3",
    "TRPL4": "ISAE4",
    "NTCO3": "NATU3",
}


def normalize(text: object) -> str:
    """Lower case, without accents and with single spaces."""
    decomposed = unicodedata.normalize("NFKD", str(text or ""))
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(plain.casefold().split())


def symbol_of(product: object) -> str | None:
    """Trading symbol in a product or symbol cell; ``None`` when it is not a share or quota."""
    head = str(product or "").split(" - ")[0].strip().upper()
    match = _SYMBOL.fullmatch(head)
    if match is None or int(re.search(r"\d+$", match[1])[0]) in _SUBSCRIPTION_SUFFIXES:
        return None
    return match[1]
