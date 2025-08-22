import types
import requests
import builtins
import astros  

class Resp:
    def __init__(self, status_code=200, text="OK", headers=None, raise_http_error=False):
        self.status_code = status_code
        self.text = text
        self.headers = headers or {}
        self._raise = raise_http_error

    def raise_for_status(self):
        if self._raise or self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeQuery:
    def __init__(self, first_row_tuple):
        self.first_row = first_row_tuple


class FakeCHClient:
    def __init__(self):
        self.inserts = []
        self.commands = []
        self.queries = []

    def insert(self, table, data, column_names):
        self.inserts.append((table, data, column_names))

    def command(self, sql):
        self.commands.append(sql)

    def query(self, sql):
        self.queries.append(sql)
        if "SELECT count()" in sql:
            return FakeQuery((len(self.inserts),))
        return FakeQuery((1,))


def test_fetch_success(monkeypatch):
    monkeypatch.setattr(astros.requests, "get", lambda url, timeout=15: Resp(200, '{"ok":1}'))
    out = astros.fetch_with_retries("http://x/y", max_attempts=5, base_sleep=0.001)
    assert out == '{"ok":1}'


def test_fetch_retries_then_success(monkeypatch):
    calls = []
    seq = iter([Resp(503), Resp(200, '{"ok":1}')])

    def fake_get(url, timeout=15):
        calls.append(url)
        return next(seq)

    sleeps = []
    monkeypatch.setattr(astros.requests, "get", fake_get)
    monkeypatch.setattr(astros.time, "sleep", lambda s: sleeps.append(s))

    out = astros.fetch_with_retries("http://x/y", max_attempts=5, base_sleep=1.0)
    assert out == '{"ok":1}'
    assert len(calls) == 2
    assert sleeps == [1.0]


def test_fetch_exhausts_and_raises(monkeypatch):
    seq = [Resp(503)] * 5
    idx = {"i": 0}

    def fake_get(url, timeout=15):
        i = idx["i"]
        idx["i"] += 1
        return seq[i]

    sleeps = []
    monkeypatch.setattr(astros.requests, "get", fake_get)
    monkeypatch.setattr(astros.time, "sleep", lambda s: sleeps.append(s))

    try:
        astros.fetch_with_retries("http://x/y", max_attempts=5, base_sleep=0.01)
        assert False, "Ожидался RuntimeError"
    except RuntimeError:
        pass

    assert len(sleeps) == 4
    assert sleeps[0] < sleeps[1] <= sleeps[2] <= sleeps[3]


def test_fetch_non_retryable_status(monkeypatch):
    calls = []
    def fake_get(url, timeout=15):
        calls.append(url)
        return Resp(status_code=404, raise_http_error=True)

    monkeypatch.setattr(astros.requests, "get", fake_get)
    monkeypatch.setattr(astros.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("sleep не должен вызываться")))

    raised = False
    try:
        astros.fetch_with_retries("http://x/y", max_attempts=5, base_sleep=0.001)
    except requests.HTTPError:
        raised = True

    assert raised, "Ожидался HTTPError при 404"
    assert len(calls) == 1, "Неретрабельный статус не должен ретраиться"


def test_insert_raw_json_calls_client_insert(monkeypatch):
    client = FakeCHClient()
    astros.RAW_TABLE = "astronautics.raw_people"
    astros.insert_raw_json(client, "http://api", '{"a":1}')
    assert client.inserts == [
        ("astronautics.raw_people", [("http://api", '{"a":1}')], ["source_url", "raw_json"])
    ]


def test_optimize_calls_both_tables(monkeypatch):
    client = FakeCHClient()
    astros.RAW_TABLE = "astronautics.raw_people"
    astros.optimize_for_dedup(client)
    assert any("OPTIMIZE TABLE astronautics.raw_people FINAL" in cmd for cmd in client.commands)
    assert any("OPTIMIZE TABLE astronautics.people FINAL" in cmd for cmd in client.commands)


def test_main_happy_path(monkeypatch, capsys):
    sample_json = '{"message":"success","people":[{"name":"A","craft":"ISS"}],"number":1}'
    monkeypatch.setattr(astros.requests, "get", lambda url, timeout=15: Resp(200, sample_json))

    fake_client = FakeCHClient()
    monkeypatch.setattr(astros.clickhouse_connect, "get_client", lambda **kwargs: fake_client)

    astros.RAW_TABLE = "astronautics.raw_people"
    astros.main()

    assert fake_client.inserts and fake_client.inserts[0][0] == "astronautics.raw_people"

    out = capsys.readouterr().out
    assert "astronautics.people rows:" in out
