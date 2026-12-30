"""Extracts positioned text from an untrusted PDF. Runs alone, as a separate process.

Reads the file from stdin and writes JSON to stdout, touching neither the disk nor the
network. A crafted PDF can loop or exhaust memory, and only a process can be stopped. It
imports nothing from the app, so it also starts fast and holds no secret.
"""

import io
import json
import sys

MAX_PAGES = 60
_MAX_FRAGMENTS = 60_000
_MAX_TEXT = 200
_MAX_MEMORY = 384 * 1024 * 1024
_MAX_CPU_SECONDS = 15


def _limit_resources() -> None:
    try:
        import resource
    except ImportError:  # Windows, só no desenvolvimento
        return
    resource.setrlimit(resource.RLIMIT_AS, (_MAX_MEMORY, _MAX_MEMORY))
    resource.setrlimit(resource.RLIMIT_CPU, (_MAX_CPU_SECONDS, _MAX_CPU_SECONDS))


def extract(content: bytes) -> dict:
    """``{"pages": [[[x, y, text], ...], ...]}`` or ``{"error": reason}``."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    # Há PDF cifrado que abre sem senha; só o que pede uma é recusado.
    if reader.is_encrypted and not reader.decrypt(""):
        return {"error": "password"}
    if len(reader.pages) > MAX_PAGES:
        return {"error": "pages"}
    pages, total = [], 0
    for page in reader.pages:
        fragments: list[list] = []

        def visit(text, matrix, text_matrix, _font, _size, fragments=fragments):
            if text.strip():
                x, y = text_matrix[4], text_matrix[5]
                fragments.append(
                    [
                        round(x * matrix[0] + y * matrix[2] + matrix[4], 1),
                        round(x * matrix[1] + y * matrix[3] + matrix[5], 1),
                        text.strip()[:_MAX_TEXT],
                    ]
                )

        page.extract_text(visitor_text=visit)
        total += len(fragments)
        if total > _MAX_FRAGMENTS:
            return {"error": "pages"}
        pages.append(fragments)
    return {"pages": pages}


def main() -> None:
    _limit_resources()
    try:
        result = extract(sys.stdin.buffer.read())
    except Exception:  # o pypdf levanta tipos variados em PDF malformado
        result = {"error": "unreadable"}
    sys.stdout.write(json.dumps(result))


if __name__ == "__main__":
    main()
