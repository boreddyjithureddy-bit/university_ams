import os
import sys
import tempfile
from pathlib import Path

# Set before the application is imported. TEST_DATABASE_URL may point at a throwaway MySQL database:
# every table in it is dropped at the start of the run.
_tmp = Path(tempfile.mkdtemp(prefix="ams-test-"))
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-to-be-valid"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "Test-Password-123"
os.environ["UPLOAD_DIR"] = str(_tmp / "uploads")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402

PASSWORD = "Test-Password-123"
USERS = {
    "admin": "admin@example.com", "chancellor": "ananya.rao", "vc": "vikram.iyer", "registrar": "meera.nair",
    "finance": "suresh.reddy", "hr": "farah.khan", "dean": "lakshmi.menon", "hod": "arjun.sharma",
    "faculty": "priya.das", "staff": "ravi.kumar", "committee": "deepak.joshi",
}


class Api:
    def __init__(self, client, token, me):
        self.client, self.me = client, me
        self.headers = {"Authorization": f"Bearer {token}"}

    def call(self, method, path, expect=(200, 201, 204), **kwargs):
        response = self.client.request(method, path, headers=self.headers, **kwargs)
        codes = (expect,) if isinstance(expect, int) else expect
        assert response.status_code in codes, f"{method} {path} -> {response.status_code}: {response.text[:400]}"
        if response.headers.get("content-type", "").startswith("application/json"):
            return response.json()
        return response.content

    def get(self, path, **kwargs):
        return self.call("GET", path, **kwargs)

    def post(self, path, body=None, **kwargs):
        return self.call("POST", path, json=body, **kwargs)

    def patch(self, path, body, **kwargs):
        return self.call("PATCH", path, json=body, **kwargs)


@pytest.fixture(scope="session")
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed(sample=True)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def users(client):
    result = {}
    for key, name in USERS.items():
        email = name if "@" in name else f"{name}@sample.example.edu"
        token = client.post("/api/auth/token", json={"email": email, "password": PASSWORD}).json()["access_token"]
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
        result[key] = Api(client, token, me)
    return result
