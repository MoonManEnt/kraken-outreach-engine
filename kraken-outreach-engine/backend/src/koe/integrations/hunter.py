import httpx
from koe.integrations.base import EmailVerificationAdapter


class HunterAdapter(EmailVerificationAdapter):
    BASE_URL = "https://api.hunter.io/v2"

    def __init__(self, api_key: str):
        self._api_key = api_key

    async def verify_email(self, email: str) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.BASE_URL}/email-verifier",
                params={"email": email, "api_key": self._api_key},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json().get("data", {})
        return {
            "deliverable": data.get("result") == "deliverable",
            "score": data.get("score", 0),
            "reason": data.get("result", "unknown"),
        }


class MockHunterAdapter(EmailVerificationAdapter):
    async def verify_email(self, email: str) -> dict:
        deliverable = not email.startswith("bad_")
        return {
            "deliverable": deliverable,
            "score": 85 if deliverable else 15,
            "reason": "deliverable" if deliverable else "invalid_email",
        }
