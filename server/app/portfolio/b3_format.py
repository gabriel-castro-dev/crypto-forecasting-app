"""Names used by the Excel reports of "Área do Investidor", the B3 site for investors.

Everything that depends on how B3 writes the files is here, so that a change there is a
change in this file only. B3 does not publish the format. It was taken from public code
that reads these files. Movimentação was checked against a real file on 2026-12-30, with
shares, FII, ETF, CDB, LCI and LIG; Posição and Tesouro still come only from these:

- https://github.com/henriquecorrea27/carteira-b3/blob/main/backend/tests/fixtures/b3/README.md
- https://github.com/bducraux/ia-invest/blob/main/extractors/b3_movimentacao_xlsx.py
- https://github.com/tbc174/tickerlab/blob/main/scripts/gerar_planilhas_de_exemplo.py
- https://github.com/knuppe/treasury/tree/main/crates/treasury-core/src/import/b3
- https://github.com/lralles/b3-portfolio-manager/tree/main/src/ingestion
- https://github.com/blahxjr/invest-br/tree/main/docs/exemplos (Posição de renda fixa)
- https://github.com/slipalison/prumo/blob/main/docs/importacao-b3.md (Tesouro)

Names are compared without accents, case or repeated spaces, and unknown columns are
ignored. Write them here in lower case and without accents.
"""

import re
import unicodedata

from app.portfolio.fixed_income import Indexer, MovementKind, Paper, PaperKind
from app.portfolio.models import TransactionKind

# Movimentação: uma aba, uma linha por movimento.
DIRECTION = "entrada/saida"
DATE = "data"
MOVEMENT = "movimentacao"
PRODUCT = "produto"
QUANTITY = "quantidade"
UNIT_PRICE = "preco unitario"
TOTAL = "valor da operacao"
INSTITUTION = "instituicao"  # não é obrigatória
MOVEMENTS_COLUMNS = {DIRECTION, DATE, MOVEMENT, PRODUCT, QUANTITY, UNIT_PRICE, TOTAL}

# Posição: uma aba por tipo de ativo.
SYMBOL = "codigo de negociacao"
CLOSING_PRICE = "preco de fechamento"
POSITION_COLUMNS = {SYMBOL, QUANTITY, CLOSING_PRICE}

# Abas "Renda Fixa" e "Tesouro Direto": sem código de negociação e sem a taxa contratada.
PAPER_CODE = "codigo"
ISSUER = "emissor"
INDEXER = "indexador"
ISSUED_ON = "data de emissao"
MATURITY = "vencimento"
APPLIED = "valor aplicado"  # só no Tesouro
PAPERS_COLUMNS = {PRODUCT, INDEXER, MATURITY, QUANTITY}
# Do melhor para o pior: a curva é o que o papel rende até o vencimento; MTM é o preço de
# mercado; o Tesouro traz o valor bruto.
PAPER_VALUES = (
    "valor atualizado curva",
    "valor bruto",
    "valor atualizado mtm",
    "valor atualizado fechamento",
    "valor atualizado",
)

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

# Motivos mostrados à pessoa para o que fica de fora de propósito.
CUSTODY = "Troca de corretora: a quantidade não muda"
SUBSCRIPTION = "Direito de subscrição: não é posição"
REPEATED = "Repete um negócio que já entra pela liquidação"
UPDATE = "Atualização de cadastro: a quantidade não muda"
LENDING = "Empréstimo de ativos: a quantidade não muda"
NOT_FOLLOWED = "Produto que o app ainda não acompanha, como opção, futuro ou direito"

# Movimentos que não mudam a carteira ou repetem outro.
IRRELEVANT = {
    "atualizacao": UPDATE,
    "transferencia": CUSTODY,
    "emprestimo": LENDING,
    # A saída da fração; o dinheiro vem em "leilão de fração".
    "fracao em ativos": "Fração de um evento: entra quando o dinheiro da venda chega",
    "compra": REPEATED,
    "venda": REPEATED,
    "compra / venda": REPEATED,
    "direito de subscricao": SUBSCRIPTION,
    "direitos de subscricao - exercido": SUBSCRIPTION,
    "direitos de subscricao - nao exercido": SUBSCRIPTION,
    "cessao de direitos": SUBSCRIPTION,
    "cessao de direitos - solicitada": SUBSCRIPTION,
    "solicitacao de subscricao": SUBSCRIPTION,
    "recibo de subscricao": SUBSCRIPTION,
}
# Provento que só mudou de corretora: "Dividendo - Transferido".
TRANSFERRED_SUFFIX = " - transferido"

# Renda fixa: (sentido, movimento) → o que aconteceu com o papel.
PAPER_MOVEMENTS = {
    (CREDIT, "aplicacao"): MovementKind.APPLICATION,
    (CREDIT, "compra"): MovementKind.APPLICATION,
    (CREDIT, "compra / venda"): MovementKind.APPLICATION,
    (CREDIT, SETTLEMENT): MovementKind.APPLICATION,
    (DEBIT, "resgate"): MovementKind.REDEMPTION,
    (DEBIT, "resgate antecipado"): MovementKind.REDEMPTION,
    (DEBIT, "resgate total"): MovementKind.REDEMPTION,
    (DEBIT, "vencimento"): MovementKind.REDEMPTION,
    (DEBIT, "venda"): MovementKind.SALE,
    (DEBIT, "compra / venda"): MovementKind.SALE,
    (DEBIT, SETTLEMENT): MovementKind.SALE,
    (CREDIT, "juros"): MovementKind.INTEREST,
    (CREDIT, "pagamento de juros"): MovementKind.INTEREST,
}
# Movimentos de renda fixa que não mudam a quantidade.
PAPER_IRRELEVANT = {"transferencia": CUSTODY, "atualizacao": UPDATE}

_PAPER_KINDS = {k.value: k for k in set(PaperKind) - {PaperKind.TREASURY, PaperKind.OTHER}} | {
    "deb": PaperKind.DEBENTURE,
    "debenture": PaperKind.DEBENTURE,
}
_PAPER_CODE = re.compile(r"[A-Z0-9]{5,20}")
_TREASURY = "tesouro "
# Quem guarda o papel, e não quem o emitiu.
# A B3 escreve "BANCO EXEMPLO S/A"; na tela, "Banco Exemplo".
_COMPANY_ENDING = re.compile(r"[ ,-]+s\.?/?a\.?$", re.IGNORECASE)
_LINKING_WORDS = {"de", "da", "do", "das", "dos", "e"}
_BROKER = re.compile(r"corretora|distribuidora|valores mobiliarios|\b(ctvm|dtvm|cctvm)\b")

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


def movement_name(cell: object) -> str:
    """Normalized movement, without the slash of "RESGATE ANTECIPADO/"."""
    return normalize(cell).rstrip("/ ")


def is_paper(product: object) -> bool:
    """Whether a product cell describes fixed income, even without a readable code."""
    text = normalize(product)
    return text.startswith(_TREASURY) or text.split(" - ")[0] in _PAPER_KINDS


def paper_of(product: object, code: object = None) -> Paper | None:
    """Paper of a product cell such as "CDB - CDB1234ABCD - BANCO X S/A".

    Args:
        code: The code, when the report has a column for it.
    """
    text = normalize(product)
    if text.startswith(_TREASURY):
        # O título não tem código: o nome, que traz o tipo e o ano, o identifica.
        return Paper(
            code=text.upper()[:60],
            kind=PaperKind.TREASURY,
            issuer="Tesouro Nacional",
            indexer=_treasury_indexer(text),
        )
    parts = [part.strip() for part in str(product or "").split(" - ")]
    kind = _PAPER_KINDS.get(normalize(parts[0]))
    code = str(code or (parts[1] if len(parts) > 1 else "")).strip().upper()
    if kind is None or not _PAPER_CODE.fullmatch(code):
        return None
    return Paper(code=code, kind=kind, issuer=issuer_of(" - ".join(parts[2:])))


def issuer_of(cell: object) -> str | None:
    """Name of the bank as people write it; ``None`` for the broker that only keeps the paper."""
    name = " ".join(str(cell or "").split())[:120]
    if not name or _BROKER.search(normalize(name)):
        return None
    return " ".join(_bank_word(word) for word in _COMPANY_ENDING.sub("", name).split())


def _bank_word(word: str) -> str:
    """ "BANCO" becomes "Banco"; "DE" becomes "de"; short names such as "BTG" stay."""
    if word.lower() in _LINKING_WORDS:
        return word.lower()
    return word.capitalize() if word.isupper() and len(word) > 3 else word


def indexer_of(cell: object) -> Indexer | None:
    """Index of the "Indexador" column. "DI" does not tell a percentage from a spread."""
    text = normalize(cell)
    if not text or text == "-":
        return None
    if re.search(r"\b(c?di)\b", text):
        return Indexer.CDI
    for word, indexer in (
        ("pre", Indexer.PREFIXED),
        ("selic", Indexer.SELIC),
        ("ipca", Indexer.IPCA),
    ):
        if word in text:
            return indexer
    return Indexer.OTHER


def _treasury_indexer(name: str) -> Indexer:
    if "selic" in name:
        return Indexer.SELIC
    if "prefixado" in name:
        return Indexer.PREFIXED
    return Indexer.OTHER if "igpm" in name else Indexer.IPCA  # IPCA+, Renda+ e Educa+
