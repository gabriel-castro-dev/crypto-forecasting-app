"""FastAPI application entrypoint (uvicorn app.main:app)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers import routers
from app.controllers.errors import register_error_handlers
from app.schemas.market import HealthOut
from config import get_settings, setup_logging


def create_app() -> FastAPI:
    """Build the API application with CORS, routers and the public health check."""
    setup_logging()
    settings = get_settings()
    if not settings.SUPABASE_PUBLISHABLE_KEY:
        raise RuntimeError("SUPABASE_PUBLISHABLE_KEY is required to run the API")
    application = FastAPI(
        title="Crypto Forecasting API",
        version=settings.API_VERSION,
        description=(
            "API de dados de mercado cripto: candles OHLCV, indicadores técnicos "
            "calculados e snapshots 24h dos top 20 ativos por volume da Binance. "
            "**Auth**: envie `Authorization: Bearer <access_token>` do Supabase Auth "
            "em todas as rotas `/api/v1/*`. O token é validado localmente (JWKS) e as "
            "consultas rodam sob o RLS do usuário. Obtenha um token autenticando no "
            "Supabase Auth (`POST {SUPABASE_URL}/auth/v1/token?grant_type=password`)."
        ),
        openapi_tags=[
            {"name": "health", "description": "Liveness da API (público)."},
            {
                "name": "assets",
                "description": "Ativos da B3 e de cripto no mesmo formato, com barras diárias "
                "e proventos.",
            },
            {
                "name": "quotes",
                "description": "Preço atual da B3, com cerca de 15 minutos de atraso. Nada é gravado.",
            },
            {"name": "benchmarks", "description": "CDI e Ibovespa, para comparação."},
            {
                "name": "news",
                "description": "Manchetes por mercado, com fonte e link. As de um ativo ficam em "
                "`/assets/{market}/{symbol}/news`.",
            },
            {
                "name": "market",
                "description": "Resumo do último pregão da B3 e proventos anunciados.",
            },
            {"name": "symbols", "description": "Pares de cripto rastreados pela plataforma."},
            {"name": "klines", "description": "Candles OHLCV por timeframe (15m, 1h, 1d)."},
            {
                "name": "features",
                "description": "Indicadores técnicos calculados (SMA, EMA, RSI, MACD, "
                "Bollinger, ATR...). `24h` é sinônimo de `1d`.",
            },
            {"name": "tickers", "description": "Snapshot 24h mais recente por ativo."},
            {
                "name": "forecasts",
                "description": "Previsões de preço do modelo de ML (curva de 1–7 dias "
                "com banda de incerteza, run mais recente). `is_fallback=true` indica "
                "curva naive publicada porque o campeão não passou no gate.",
            },
            {
                "name": "portfolios",
                "description": "Carteiras da pessoa: posições, desempenho, proventos, risco, "
                "lançamentos e importação dos relatórios da B3. Só a dona vê e altera.",
            },
            {
                "name": "fixed-income",
                "description": "Renda fixa de uma carteira: papéis, movimentos e valor, com a "
                "origem do valor de cada um.",
            },
            {
                "name": "funds",
                "description": "Fundos de investimento da pessoa, vindos do extrato do banco ou "
                "lançados à mão, com a cota diária da CVM.",
            },
            {
                "name": "orders",
                "description": "Ordens simuladas, com dinheiro fictício, e preparadas, que a "
                "pessoa executa na corretora. Nenhuma ordem é enviada a uma corretora.",
            },
            {
                "name": "notifications",
                "description": "Avisos do sino, calculados na hora. Só o que foi lido é gravado.",
            },
            {"name": "account", "description": "Cópia e exclusão dos dados da pessoa."},
            {
                "name": "freshness",
                "description": "Data do último dado de cada fonte e aviso de coleta parada.",
            },
            {
                "name": "auth",
                "description": "Ponte de identidade: emite custom token do Firebase "
                "para o usuario autenticado no Supabase.",
            },
            {
                "name": "preferences",
                "description": "Preferencias do usuario autenticado (Firestore): dados "
                "pessoais, notificacoes e acessibilidade.",
            },
            {
                "name": "insights",
                "description": "Textos gerados por LLM (OpenCode Zen com fallback para "
                "OpenRouter) sobre os numeros do dia. Cache global por mercado e dia; nunca "
                "inventa dados.",
            },
        ],
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            origin.strip() for origin in settings.API_CORS_ORIGINS.split(",") if origin.strip()
        ],
        allow_credentials=True,
        allow_methods=["GET", "PUT", "PATCH", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    register_error_handlers(application)
    for router in routers:
        application.include_router(router)

    @application.get("/health", tags=["health"])
    def health() -> HealthOut:  # público: sem auth e sem banco (monitoramento da VM)
        return HealthOut(status="ok", version=settings.API_VERSION)

    return application


app = create_app()
