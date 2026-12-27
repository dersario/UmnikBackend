class AppError(Exception):
    """Base domain exception mapped to HTTP responses in main.py."""

    status_code: int = 500
    detail: str = "Внутренняя ошибка сервера"

    def __init__(self, detail: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        super().__init__(self.detail)


class UnauthorizedError(AppError):
    status_code = 401
    detail = "Неверные учётные данные или недействительный токен"


class ForbiddenError(AppError):
    status_code = 403
    detail = "Недостаточно прав для выполнения операции"


class NotFoundError(AppError):
    status_code = 404
    detail = "Запрашиваемый ресурс не найден"


class ConflictError(AppError):
    status_code = 409
    detail = "Конфликт состояния ресурса"


class ValidationDomainError(AppError):
    status_code = 422
    detail = "Ошибка валидации бизнес-правил"
