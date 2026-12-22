"""Importing this package registers every problem template."""

from src.generator import (  # noqa: F401
    compound_interest,
    currency,
    discount,
    dps,
    emi,
    more_general,
    more_interest,
    more_shopping,
    multi_step,
    percent_change,
    profit_loss,
    simple_interest,
    vat,
)
from src.generator import more_backwards  # noqa: F401,E402  (last: keeps older template order)
from src.generator import fresh_test  # noqa: F401,E402  (after: keeps older template order)
from src.generator import fresh_test_2  # noqa: F401,E402  (after: keeps older template order)
from src.generator.core import TEMPLATES, make_example  # noqa: F401
