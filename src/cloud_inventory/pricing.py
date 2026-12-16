"""Pricing table. On-demand Linux prices per hour in USD (us-east-1)."""

from .errors import UnknownInstanceType

# average hours in a month: 24 * 365 / 12
HOURS_PER_MONTH = 730

PRICES = {
    "t3.micro": 0.0104,
    "t3.small": 0.0208,
    "t3.medium": 0.0416,
    "t3.large": 0.0832,
    "m5.large": 0.096,
    "m5.xlarge": 0.192,
    "c5.large": 0.085,
}


def hourly_price(instance_type):
    """Return the hourly price or raise UnknownInstanceType."""
    try:
        return PRICES[instance_type]
    except KeyError:
        raise UnknownInstanceType(instance_type) from None
