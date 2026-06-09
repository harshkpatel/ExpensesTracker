from decimal import Decimal, ROUND_HALF_UP


def amount_to_cents(amount: float | int | str | Decimal) -> int:
    decimal_amount = Decimal(str(amount))
    return int((decimal_amount * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def cents_to_amount(cents: int | None) -> float:
    if cents is None:
        return 0.0
    return float((Decimal(cents) / Decimal("100")).quantize(Decimal("0.01")))
