"""Errors of the database that callers treat in a specific way."""

from postgrest.exceptions import APIError

# PGRST205: fora do cache de schema do PostgREST. 42P01: undefined_table do Postgres.
_MISSING_TABLE_CODES = {"PGRST205", "42P01"}


def is_missing_table(error: APIError) -> bool:
    """Tell whether the code reached production before the migration it needs."""
    return error.code in _MISSING_TABLE_CODES
