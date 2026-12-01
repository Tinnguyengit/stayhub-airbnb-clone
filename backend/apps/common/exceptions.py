from rest_framework.views import exception_handler


class DomainError(Exception):
    """Lỗi nghiệp vụ (vd: phòng đã có người đặt). Được chuyển thành HTTP 400."""

    def __init__(self, message, code="domain_error", status_code=400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def custom_exception_handler(exc, context):
    from rest_framework.response import Response

    if isinstance(exc, DomainError):
        return Response(
            {"detail": exc.message, "code": exc.code}, status=exc.status_code
        )
    return exception_handler(exc, context)
