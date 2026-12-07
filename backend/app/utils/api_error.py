
class APIError(Exception):
    """Custom application-level API exception."""

    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: str = "application_error",
    ):
        self.status_code = status_code
        self.detail = detail
        self.error_code = error_code

        super().__init__(detail)
