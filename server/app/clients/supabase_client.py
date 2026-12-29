from supabase import Client, create_client

from config import Settings, get_settings


def get_supabase_client(settings: Settings | None = None) -> Client:
    """Initialize and return the service_role connection used by the jobs.

    It bypasses RLS, so the API never uses it: controllers inject the
    per-request client from ``app.controllers.deps.get_rls_supabase``.

    Args:
        settings: Optional pre-built settings; defaults to the cached
            application settings.

    Returns:
        A Supabase client instance bound to the configured project.

    Raises:
        RuntimeError: When ``SUPABASE_KEY`` is not configured.
    """
    settings = settings or get_settings()
    if not settings.SUPABASE_KEY:
        raise RuntimeError(
            "SUPABASE_KEY (service_role) não configurada: só os jobs usam esta conexão. "
            "Na API, injete o client por request (get_rls_supabase)."
        )
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
