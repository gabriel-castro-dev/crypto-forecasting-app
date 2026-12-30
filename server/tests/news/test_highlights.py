"""Which headlines are worth the bell. Every title is invented."""

from datetime import date

from app.news.highlights import Topic, main_stories

START = date(2027, 1, 12)
WEIGHTS = {"EXEM3": 0.60, "EXEM4": 0.05, "OUTR3": 0.04, "TERC3": 0.31}
SINCE = dict.fromkeys(WEIGHTS, date(2026, 1, 1))


def row(number, title, *symbols, source="infomoney", at="2027-01-13T12:00:00+00:00"):
    return {
        "id": number,
        "source": source,
        "title": title,
        "url": f"https://exemplo.test/{number}",
        "published_at": at,
        "symbols": set(symbols),
    }


def shown(*rows, weights=WEIGHTS, since=SINCE, topics=tuple(Topic)):
    return [s.rows[0]["id"] for s in main_stories(rows, weights, since, topics, START)]


def test_a_light_asset_needs_two_newspapers_and_a_heavy_one_does_not():
    light = row(1, "Outra SA troca de presidente", "OUTR3")
    assert shown(light) == []
    assert shown(row(2, "Terceira SA troca de presidente", "TERC3")) == [2]
    assert shown(light, row(3, "Outra SA anuncia novo presidente", "OUTR3", source="valor")) == [1]
    # Mesma redação, e o mesmo jornal de novo, contam uma vez.
    pair = [
        row(4, "Outra SA abre fábrica nova", "OUTR3", source=s) for s in ("valor", "valor-investe")
    ]
    assert shown(*pair) == []


def test_the_same_subject_is_told_once():
    rows = [
        row(1, "Terceira SA lucra R$ 2 bilhões no trimestre", "TERC3"),
        row(2, "Lucro da Terceira SA no trimestre chega a R$ 2 bilhões", "TERC3", source="valor"),
        row(3, "Terceira SA fecha acordo com sindicato", "TERC3"),
    ]
    assert shown(*rows) == [1]


def test_most_told_first_then_the_heaviest_and_two_a_day():
    rows = [
        row(1, "Exemplo SA inaugura centro de pesquisa", "EXEM3"),
        row(2, "Terceira SA troca diretor financeiro", "TERC3"),
        row(3, "Outra SA suspende produção em Minas", "OUTR3"),
        row(4, "Outra SA suspende produção após chuva", "OUTR3", source="valor"),
        row(5, "Terceira SA paga dívida antiga", "TERC3", at="2027-01-14T12:00:00+00:00"),
    ]
    assert shown(*rows) == [3, 1, 5]


def test_two_shares_of_one_company_are_one_subject():
    rows = [
        row(1, "Exemplo SA inaugura centro de pesquisa", "EXEM3", "EXEM4"),
        row(2, "Exemplo SA vende terreno antigo", "EXEM4", source="valor"),
        row(3, "Exemplo SA vende terreno por R$ 5 milhões", "EXEM4"),
    ]
    assert shown(*rows) == [2]


def test_lists_and_advice_never_enter():
    assert shown(
        row(1, "Ações recomendadas: Exemplo SA lidera", "EXEM3"),
        row(2, "Vale a pena ter Exemplo SA?", "EXEM3"),
        row(3, "Exemplo SA: preço-alvo sobe", "EXEM3"),
        row(4, "Exemplo, Outra, Terceira e Quarta divulgam balanço", "EXEM3", "OUTR3", "TERC3", "QUAR3"),
    ) == []  # fmt: skip


def test_market_subjects_need_two_newspapers_and_the_interest_of_the_person():
    rates = [
        row(1, "Copom sobe Selic para 15,25%"),
        row(2, "Selic sobe para 15,25%, decide Copom", source="agencia-brasil"),
    ]
    tax = [
        row(3, "Senado aprova imposto de 5% sobre LCI e LCA"),
        row(4, "Imposto sobre LCI e LCA passa no Senado", source="valor"),
    ]
    assert shown(rates[0]) == []
    assert shown(*rates, *tax, weights={}, since={}) == [1, 3]
    assert shown(*rates, *tax, weights={}, since={}, topics=[Topic.TAX]) == [3]


def test_an_old_story_told_again_and_what_came_before_the_purchase_are_left_out():
    old = row(
        1, "Terceira SA lucra R$ 2 bilhões no trimestre", "TERC3", at="2027-01-11T20:00:00+00:00"
    )
    again = row(2, "Terceira SA lucra 2 bilhões", "TERC3", at="2027-01-12T10:00:00+00:00")
    assert shown(old, again) == []
    assert shown(again) == [2]
    assert shown(again, since=SINCE | {"TERC3": date(2027, 1, 13)}) == []


def test_opinion_of_analysts_never_enters():
    rows = [
        row(1, "Banco Exemplo vê Exemplo SA dobrando de valor", "EXEM3") | {"topic": "analysts"},
        row(2, "Exemplo SA vai dobrar, vê Banco Exemplo", "EXEM3", source="valor")
        | {"topic": "analysts"},
    ]
    assert shown(*rows) == []


def test_what_only_the_ai_model_kept_never_enters():
    # As regras não reconhecem estes títulos: podem ser opinião que a IA tomou por fato.
    kept = {"topic": "economy", "label": "rates"}
    titles = ("Fulano diz que CDI cai em 2028", "CDI cai em 2028, diz Fulano")
    rows = [row(1, titles[0]) | kept, row(2, titles[1], source="valor") | kept]
    assert shown(*rows) == []


def test_payout_of_a_held_company_needs_one_newspaper():
    payout = row(1, "Outra SA aprova JCP de R$ 0,10", "OUTR3") | {"topic": "payouts"}
    assert shown(payout) == [1]
    # A agenda da semana cita várias e não é o anúncio de nenhuma.
    agenda = row(2, "Outra SA e Alheia SA pagam nesta semana", "OUTR3", "ALHE3")
    assert shown(agenda | {"topic": "payouts"}) == []


def test_war_oil_and_inflation_need_two_newspapers():
    war = {"topic": "world", "label": "war"}
    pairs = {
        "war": ("Rússia ataca porto da Ucrânia", "Ataque da Rússia ao porto da Ucrânia"),
        "oil": ("Petróleo sobe 8% no dia", "Petróleo sobe 8% e assusta"),
        "inflation": ("Inflação de maio fica em 0,2%", "Inflação fica em 0,2% em maio"),
    }
    for label, (first, second) in pairs.items():
        fields = war if label == "war" else {}
        one = row(1, first, source="agencia-brasil") | fields
        same_newsroom = row(2, second, source="agencia-brasil-mundo") | fields
        assert shown(one, same_newsroom) == []
        assert shown(one, row(3, second, source="valor") | fields) == [1]
    # "Ataque" de outro assunto não é guerra.
    hackers = [row(n, "Ataque a sites de banco", source=s) for n, s in enumerate(("valor", "x"))]
    assert shown(*hackers) == []
