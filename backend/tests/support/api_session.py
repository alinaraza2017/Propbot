"""Signs in through the API and returns authorisation headers."""

from fastapi.testclient import TestClient

from tests.support.account_factory import DEFAULT_PASSWORD


class ApiSession:
    """Helper that logs a user in through POST /auth/login."""

    def __init__(self, client: TestClient) -> None:
        """Keep the test client."""
        self._client = client

    def headers_for(self, email: str, password: str = DEFAULT_PASSWORD) -> dict[str, str]:
        """Bearer header of a fresh session for `email`."""
        response = self._client.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}
