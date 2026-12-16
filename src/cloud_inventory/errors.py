"""Custom exceptions used across the package."""


class InventoryError(Exception):
    """A user-facing problem (bad file, AWS error...). Shown as a clear message."""


class UnknownInstanceType(Exception):
    """The instance type has no price in the pricing table."""
