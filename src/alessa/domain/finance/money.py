from decimal import Decimal, InvalidOperation


def to_minor_units(amount: str | Decimal) -> int:
    """Convert an exact MXN amount to signed cents."""
    if not isinstance(amount, (str, Decimal)):
        raise TypeError("Money requires a decimal string or a Decimal")
    try:
        value = Decimal(amount)
    except InvalidOperation as error:
        raise ValueError("Invalid decimal amount") from error
    if not value.is_finite():
        raise ValueError("Money must be finite")

    numerator, denominator = value.as_integer_ratio()
    cents, remainder = divmod(numerator * 100, denominator)
    if remainder:
        raise ValueError("Money must be expressible in whole cents")
    return cents


def from_minor_units(cents: int) -> Decimal:
    """Convert signed cents to an exact MXN value."""
    if type(cents) is not int:
        raise TypeError("Cents must be an integer")
    return Decimal(f"{cents}e-2")
