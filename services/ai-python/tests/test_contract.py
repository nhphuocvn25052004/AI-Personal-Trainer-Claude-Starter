"""Đối chiếu response thật với contract trong packages/contracts."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jsonschema import validate

from app import observability
from app.main import app

CONTRACTS = Path(__file__).parents[3] / "packages" / "contracts" / "openapi"


def load(file: str) -> dict[str, Any]:
    document: dict[str, Any] = yaml.safe_load((CONTRACTS / file).read_text(encoding="utf-8"))
    return document


def resolved(document: dict[str, Any], name: str) -> dict[str, Any]:
    """Schema OpenAPI 3.0 dưới dạng JSON Schema: thay $ref nội bộ và `nullable`."""

    def convert(node: Any) -> Any:
        if isinstance(node, list):
            return [convert(item) for item in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return resolved(document, node["$ref"].rsplit("/", 1)[1])
        result = {key: convert(value) for key, value in node.items()}
        if result.pop("nullable", False) is True:
            result["type"] = [result["type"], "null"]
        return result

    converted: dict[str, Any] = convert(document["components"]["schemas"][name])
    return converted


def schema(file: str, name: str) -> dict[str, Any]:
    return resolved(load(file), name)


@pytest.fixture
def failing_client() -> TestClient:
    """App riêng dùng cùng middleware, có route cố tình lỗi."""
    test_app = FastAPI()
    observability.install(test_app)

    @test_app.get("/crash")
    def crash() -> None:
        raise RuntimeError("secret detail")

    @test_app.get("/typed")
    def typed(frames: int) -> int:
        return frames

    return TestClient(test_app)


def assert_error(response: Any, status: int, code: str) -> None:
    assert response.status_code == status
    body = response.json()
    validate(body, schema("api.yaml", "ErrorResponse"))
    assert body["error"]["code"] == code
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]


def test_health_matches_contract() -> None:
    validate(TestClient(app).get("/healthz").json(), schema("ai-service.yaml", "Health"))


def test_contract_and_app_expose_same_paths() -> None:
    assert set(load("ai-service.yaml")["paths"]) == set(app.openapi()["paths"])


def test_routing_errors() -> None:
    client = TestClient(app)
    assert_error(client.get("/missing"), 404, "not_found")
    response = client.post("/healthz")
    assert_error(response, 405, "method_not_allowed")
    assert response.headers["Allow"] == "GET"


def test_unhandled_error_hides_detail(failing_client: TestClient) -> None:
    response = failing_client.get("/crash")
    assert_error(response, 500, "internal")
    assert "secret detail" not in response.text


def test_validation_error_does_not_echo_input(failing_client: TestClient) -> None:
    response = failing_client.get("/typed", params={"frames": "private-value"})
    assert_error(response, 422, "invalid_request")
    assert "query.frames" in response.text
    assert "private-value" not in response.text


def test_request_id_kept_or_replaced() -> None:
    client = TestClient(app)
    kept = client.get("/healthz", headers={"X-Request-ID": "trace-1"})
    replaced = client.get("/healthz", headers={"X-Request-ID": 'bad"id'})
    assert kept.headers["X-Request-ID"] == "trace-1"
    assert replaced.headers["X-Request-ID"] not in {"", 'bad"id'}


def test_access_log_omits_query(
    failing_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("INFO", logger="app"):
        failing_client.get("/missing", params={"token": "s3cret"})
    lines = [observability.JsonFormatter().format(r) for r in caplog.records if r.name == "app"]
    assert len(lines) == 1
    assert '"path": "/missing"' in lines[0]
    assert "s3cret" not in lines[0]
