"""Request ID, access log JSON và định dạng lỗi thống nhất với contract."""

import json
import logging
import re
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from http import HTTPStatus
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

REQUEST_ID_HEADER = "X-Request-ID"
# Chỉ nhận ID an toàn để không chèn được nội dung lạ vào log và header.
_VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")

logger = logging.getLogger("app")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "msg": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    # Uvicorn đã gắn handler riêng trước khi import app; chuyển về cùng định dạng JSON.
    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    # Access log của uvicorn chứa query string; thay bằng log của middleware bên dưới.
    logging.getLogger("uvicorn.access").disabled = True


class ServiceError(Exception):
    """Lỗi có chủ đích trả cho bên gọi theo contract."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(code)
        self.status, self.code, self.message = status, code, message


def error_response(request: Request, status: int, code: str, message: str) -> JSONResponse:
    body = {"code": code, "message": message, "request_id": request.state.request_id}
    return JSONResponse({"error": body}, status_code=status)


async def _http_error(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, HTTPException)
    status = HTTPStatus(exc.status_code)
    response = error_response(request, status, status.name.lower(), status.phrase)
    response.headers.update(exc.headers or {})
    return response


async def _service_error(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, ServiceError)
    return error_response(request, exc.status, exc.code, exc.message)


async def _validation_error(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, RequestValidationError)
    # Chỉ nêu vị trí field, không trả lại giá trị đầu vào.
    fields = ", ".join(".".join(map(str, error["loc"])) for error in exc.errors())
    return error_response(request, 422, "invalid_request", f"invalid fields: {fields}")


async def _observe(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    start = time.perf_counter()
    request_id = request.headers.get(REQUEST_ID_HEADER, "")
    if not _VALID_REQUEST_ID.fullmatch(request_id):
        request_id = uuid4().hex
    request.state.request_id = request_id

    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled error", extra={"fields": {"request_id": request_id}})
        response = error_response(request, 500, "internal", "internal server error")
    response.headers[REQUEST_ID_HEADER] = request_id

    # Healthcheck chạy liên tục, hạ xuống DEBUG để tránh làm nhiễu log.
    quiet = request.url.path == "/healthz" and response.status_code == 200
    logger.log(
        logging.DEBUG if quiet else logging.INFO,
        "http request",
        extra={
            "fields": {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - start) * 1000),
            }
        },
    )
    return response


def install(app: FastAPI) -> None:
    app.middleware("http")(_observe)
    app.add_exception_handler(ServiceError, _service_error)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
