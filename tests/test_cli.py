import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from requests import Response, Session
from requests.exceptions import ConnectionError

from linode_inventory.cli import main


FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "inventory.json"


@pytest.fixture(autouse=True)
def no_live_requests(monkeypatch):
    def reject_request(*args, **kwargs):
        pytest.fail("Tests must not send live HTTP requests")

    monkeypatch.delenv("LINODE_TOKEN", raising=False)
    monkeypatch.setattr(Session, "request", reject_request)


def test_table_is_sorted_by_instance_id(capsys):
    assert main(["list", "--from-file", str(FIXTURE)]) == 0
    output = capsys.readouterr().out
    assert all(label in output for label in ("ID", "LABEL", "REGION", "STATUS", "PLAN"))
    assert output.index("demo-web") < output.index("demo-staging") < output.index("demo-worker")


def test_json_combines_case_insensitive_filters(capsys):
    assert main([
        "list", "--from-file", str(FIXTURE), "--region", "IN-MAA",
        "--status", "RUNNING", "--format", "json",
    ]) == 0
    captured = capsys.readouterr()
    assert not captured.err
    assert json.loads(captured.out) == [
        {"id": 101, "label": "demo-web", "region": "in-maa", "status": "running", "plan": "g6-nanode-1"}
    ]


@pytest.mark.parametrize(("format_name", "message"), [("json", "[]"), ("table", "No instances found.")])
def test_no_matching_instances(format_name, message, capsys):
    assert main([
        "list", "--from-file", str(FIXTURE), "--status", "deleting", "--format", format_name
    ]) == 0
    assert capsys.readouterr().out.strip() == message


def test_export_can_be_read_back(tmp_path, capsys):
    path = tmp_path / "export.json"
    assert main(["list", "--from-file", str(FIXTURE), "--format", "json"]) == 0
    output = capsys.readouterr().out
    path.write_text(output, encoding="utf-8")
    assert main(["list", "--from-file", str(path), "--format", "json"]) == 0
    assert capsys.readouterr().out == output


@pytest.mark.parametrize("contents", ["{no", "{}", '[{"id": true}]', '[{"id": 1, "label": "web"}]'])
def test_invalid_json_input_returns_error(contents, tmp_path, capsys):
    path = tmp_path / "bad.json"
    path.write_text(contents, encoding="utf-8")
    assert main(["list", "--from-file", str(path)]) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "Could not read inventory file" in captured.err


def test_missing_file_returns_error(tmp_path, capsys):
    assert main(["list", "--from-file", str(tmp_path / "absent.json")]) == 1
    assert "Could not read inventory file" in capsys.readouterr().err


def test_missing_token_exits_without_request(capsys):
    assert main(["list"]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "Set LINODE_TOKEN" in captured.err


def make_response(status, payload):
    response = Response()
    response.status_code = status
    response._content = json.dumps(payload).encode("utf-8")
    response.encoding = "utf-8"
    return response


def test_real_sdk_follows_mocked_pages_and_exports_only_inventory(monkeypatch, capsys):
    monkeypatch.setenv("LINODE_TOKEN", "unit-test-token")
    pages_seen = []

    def fake_request(self, method, url, **kwargs):
        request = urlsplit(url)
        assert method == "GET"
        assert request.hostname == "api.linode.com"
        assert request.path == "/v4/linode/instances"
        assert kwargs["headers"]["Authorization"] == "Bearer unit-test-token"
        page = int(parse_qs(request.query).get("page", ["1"])[0])
        pages_seen.append(page)
        return make_response(200, {
            "page": page, "pages": 2, "results": 2,
            "data": [{
                "id": 100 + page, "label": f"test-{page}", "region": "in-maa",
                "status": "running", "type": "g6-nanode-1",
                "ipv4": ["192.0.2.4"],
            }],
        })

    monkeypatch.setattr(Session, "request", fake_request)
    assert main(["list", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert pages_seen == [1, 2]
    assert [item["id"] for item in data] == [101, 102]
    assert data[0] == {
        "id": 101, "label": "test-1", "region": "in-maa",
        "status": "running", "plan": "g6-nanode-1",
    }


@pytest.mark.parametrize(("status", "message"), [
    (401, "Linode access denied"),
    (403, "Linode access denied"),
    (429, "HTTP 429"),
    (500, "HTTP 500"),
])
def test_api_failure_is_reported_without_token(status, message, monkeypatch, capsys):
    monkeypatch.setenv("LINODE_TOKEN", "unit-test-token")
    monkeypatch.setattr(
        Session, "request",
        lambda *args, **kwargs: make_response(status, {"errors": [{"reason": "unit-test-token"}]}),
    )
    assert main(["list", "--format", "json"]) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert message in captured.err
    assert "unit-test-token" not in captured.err


def test_connection_error_returns_retry_hint(monkeypatch, capsys):
    monkeypatch.setenv("LINODE_TOKEN", "unit-test-token")

    def fail_connection(*args, **kwargs):
        raise ConnectionError("network unavailable")

    monkeypatch.setattr(Session, "request", fail_connection)
    assert main(["list"]) == 1
    assert "Check the connection or try again" in capsys.readouterr().err


def test_changing_inventory_during_pagination_never_prints_partial_json(monkeypatch, capsys):
    monkeypatch.setenv("LINODE_TOKEN", "unit-test-token")

    def fake_request(self, method, url, **kwargs):
        next_page = bool(urlsplit(url).query)
        return make_response(200, {
            "page": 2 if next_page else 1,
            "pages": 3 if next_page else 2,
            "results": 3 if next_page else 2,
            "data": [{
                "id": 101, "label": "test-web", "region": "in-maa",
                "status": "running", "type": "g6-nanode-1",
            }],
        })

    monkeypatch.setattr(Session, "request", fake_request)
    assert main(["list", "--format", "json"]) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "Could not retrieve inventory" in captured.err
