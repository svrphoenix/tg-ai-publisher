class AppError(Exception):
    """Basic exception."""


class NotFoundError(AppError):
    pass


class ConflictError(AppError):
    pass
