"""Limits of the FGC, the fund of the banks that pays people back when one of them breaks.

Regulamento do FGC, annex II of Resolução CMN 4.222/2013, with the changes of Resolução
5.279/2026: https://fgc.org.br/documents/d/asset-library-52554/regulamento-fgc
- art. 2, § 2: limit for each person in each institution or group;
- art. 2, § 3: ceiling of everything paid to a person in four years.
Check again every January.
"""

from datetime import date
from decimal import Decimal

CHECKED_ON = date(2026, 12, 31)
LIMIT = Decimal(250_000)
CEILING = Decimal(1_000_000)
# A partir daqui, a soma em um banco ganha uma linha própria.
NEAR_LIMIT = Decimal(200_000)
