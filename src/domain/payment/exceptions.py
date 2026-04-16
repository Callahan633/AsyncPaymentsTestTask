class DomainError(Exception):
    pass


class InvalidStatusTransition(DomainError):
    pass


class InvalidAmount(DomainError):
    pass


class InvalidCurrency(DomainError):
    pass
