from tests.test_multiempresa import _app
from fastapi.testclient import TestClient


def test_enviament_massa_gran(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    c = TestClient(main.app)
    r = c.post('/api/login', headers={'content-length': str(300 * 1024 * 1024), 'content-type': 'application/json'}, content=b'{}')
    assert r.status_code == 413
