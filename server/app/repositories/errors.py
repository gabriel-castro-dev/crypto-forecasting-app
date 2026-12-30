"""Errors of the database that callers treat in a specific way."""

from postgrest.exceptions import APIError

# PGRST205 e PGRST202: tabela ou função fora do cache de schema do PostgREST.
# 42P01 e 42883: undefined_table e undefined_function do Postgres.
_MISSING_TABLE_CODES = {"PGRST205", "PGRST202", "42P01", "42883"}

# PGRST204: coluna fora do cache de schema, ao gravar. 42703: undefined_column, ao ler.
_MISSING_COLUMN_CODES = {"PGRST204", "42703"}

UNIQUE_VIOLATION = "23505"


def is_missing_table(error: APIError) -> bool:
    """Tell whether the code reached production before the migration it needs."""
    return error.code in _MISSING_TABLE_CODES


def is_missing_column(error: APIError) -> bool:
    """The same, when the migration only adds a column to a table that exists."""
    return error.code in _MISSING_COLUMN_CODES
