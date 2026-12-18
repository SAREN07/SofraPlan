"""Contract-compliant error responses for SofraPlan application APIs."""

import json
import logging

from fastapi import FastAPI, Request
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from pydantic_core import PydanticCustomError


logger = logging.getLogger(__name__)

FIELD_CODES = {
    "REQUIRED",
    "INVALID_TYPE",
    "INVALID_FORMAT",
    "OUT_OF_RANGE",
    "EXCESS_PRECISION",
    "NUMERIC_CAPACITY_EXCEEDED",
    "UNSUPPORTED_VALUE",
    "INCOMPATIBLE_UNIT",
    "UNKNOWN_FIELD",
}

PYDANTIC_CODES = {
    "missing": "REQUIRED",
    "extra_forbidden": "UNKNOWN_FIELD",
    "int_type": "INVALID_TYPE",
    "string_type": "INVALID_TYPE",
    "float_type": "INVALID_TYPE",
    "model_attributes_type": "INVALID_TYPE",
    "model_type": "INVALID_TYPE",
    "dict_type": "INVALID_TYPE",
    "literal_error": "UNSUPPORTED_VALUE",
    "greater_than": "OUT_OF_RANGE",
    "greater_than_equal": "OUT_OF_RANGE",
    "less_than": "OUT_OF_RANGE",
    "less_than_equal": "OUT_OF_RANGE",
    "int_parsing": "INVALID_FORMAT",
    "string_pattern_mismatch": "INVALID_FORMAT",
}

FIELD_MESSAGES = {
    "REQUIRED": "This field is required.",
    "INVALID_TYPE": "This field has an invalid type.",
    "INVALID_FORMAT": "This field has an invalid format.",
    "OUT_OF_RANGE": "This field is outside the supported range.",
    "EXCESS_PRECISION": "This value has too many decimal places.",
    "NUMERIC_CAPACITY_EXCEEDED": "This value exceeds numeric capacity.",
    "UNSUPPORTED_VALUE": "This value is not supported.",
    "INCOMPATIBLE_UNIT": "The unit is incompatible with the ingredient.",
    "UNKNOWN_FIELD": "This request field is not supported.",
}

HTTP_ERRORS = {
    400: ("MALFORMED_JSON", "The JSON request body is malformed."),
    404: ("ROUTE_NOT_FOUND", "The requested API route was not found."),
    405: ("METHOD_NOT_ALLOWED", "This HTTP method is not supported."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "The request body must be JSON."),
    422: ("VALIDATION_ERROR", "Check the submitted inputs."),
    500: ("INTERNAL_ERROR", "An unexpected server error occurred."),
    503: ("SERVICE_UNAVAILABLE", "The service is temporarily unavailable."),
}


class FieldError(BaseModel):
    field: str
    code: str
    message: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[FieldError]


class ErrorResponse(BaseModel):
    error: ErrorDetail


class APIError(Exception):
    """Explicit application error for downstream API tasks."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[FieldError] | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[FieldError] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details or [],
        )
    )

    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(mode="json"),
        headers=headers,
    )


def field_validation_error(
    field: str,
    error: PydanticCustomError,
) -> APIError:
    """Translate a domain validation error after database lookup."""
    code = error.type

    if code not in FIELD_CODES:
        code = "INVALID_FORMAT"

    return APIError(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Check the submitted inputs.",
        details=[
            FieldError(
                field=field,
                code=code,
                message=FIELD_MESSAGES[code],
            )
        ],
    )


def is_application_api(request: Request) -> bool:
    path = request.url.path
    return path == "/api/v1" or path.startswith("/api/v1/")


def field_path(location: tuple | list) -> str:
    parts = list(location)

    if parts and parts[0] in {"body", "path", "query"}:
        source = parts.pop(0)
    else:
        source = "body"

    result = ""

    for part in parts:
        if isinstance(part, int):
            result += f"[{part}]"
        else:
            result += ("." if result else "") + str(part)

    return result or source


def default_http_error(status_code: int, headers=None):
    if status_code not in HTTP_ERRORS:
        status_code = 500

    code, message = HTTP_ERRORS[status_code]

    return error_response(
        status_code,
        code,
        message,
        headers=headers,
    )


def reject_json_constant(value: str):
    raise ValueError("Nonstandard JSON constant.")


def install_error_handling(app: FastAPI) -> None:

    @app.middleware("http")
    async def validate_json_transport(request: Request, call_next):
        if is_application_api(request):
            body = await request.body()

            if body:
                content_type = (
                    request.headers.get("content-type", "")
                    .split(";", 1)[0]
                    .strip()
                    .lower()
                )

                if content_type != "application/json" and not (
                    content_type.startswith("application/")
                    and content_type.endswith("+json")
                ):
                    return default_http_error(415)

                try:
                    json.loads(
                        body,
                        parse_constant=reject_json_constant,
                    )
                except (ValueError, UnicodeError, RecursionError):
                    return default_http_error(400)

        return await call_next(request)

    @app.middleware("http")
    async def workspace_cache_control(request: Request, call_next):
        path = request.url.path
        is_workspace = (
            path == "/api/v1/pantry"
            or path.startswith("/api/v1/pantry/")
            or path == "/api/v1/grocery-list"
            or path == "/api/v1/plan"
            or path.startswith("/api/v1/plan/")
        )

        try:
            response = await call_next(request)
        except Exception as exc:
            if not is_workspace:
                raise

            logger.error(
                "Unexpected workspace error: %s",
                type(exc).__name__,
            )
            response = default_http_error(500)

        if is_workspace:
            response.headers["Cache-Control"] = "no-store"

        return response


    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ):
        if not is_application_api(request):
            return await request_validation_exception_handler(
                request, exc
            )

        errors = exc.errors()

        if any(item.get("type") == "json_invalid" for item in errors):
            return default_http_error(400)

        details = []

        for item in errors:
            error_type = item.get("type", "")

            if error_type in FIELD_CODES:
                code = error_type
            else:
                code = PYDANTIC_CODES.get(
                    error_type,
                    "INVALID_FORMAT",
                )

            details.append(
                FieldError(
                    field=field_path(item.get("loc", ())),
                    code=code,
                    message=FIELD_MESSAGES[code],
                )
            )

        details.sort(key=lambda item: (item.field, item.code))

        return error_response(
            422,
            "VALIDATION_ERROR",
            "Check the submitted inputs.",
            details,
        )

    @app.exception_handler(APIError)
    async def handle_api_error(request: Request, exc: APIError):
        return error_response(
            exc.status_code,
            exc.code,
            exc.message,
            exc.details,
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException):
        if not is_application_api(request):
            return await http_exception_handler(request, exc)

        return default_http_error(
            exc.status_code,
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        logger.error(
            "Unexpected server error: %s",
            type(exc).__name__,
        )

        if not is_application_api(request):
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal Server Error"},
            )

        return default_http_error(500)
