from fastapi import HTTPException, status


class AppHTTPException(HTTPException):
    """HTTPException con status y detail estándar."""


def unauthorized(detail: str = "No autenticado.") -> AppHTTPException:
    return AppHTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def forbidden(detail: str = "No autorizado.") -> AppHTTPException:
    return AppHTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def bad_request(detail: str) -> AppHTTPException:
    return AppHTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def not_found(detail: str = "Recurso no encontrado.") -> AppHTTPException:
    return AppHTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def conflict(detail: str) -> AppHTTPException:
    return AppHTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def too_many_requests(detail: str = "Demasiados intentos. Intente más tarde.") -> AppHTTPException:
    return AppHTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=detail)
