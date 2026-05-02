import base64
import email.mime.text
import hashlib
import time
import httpx
from koe.integrations.base import EmailSenderAdapter


class GmailAdapter(EmailSenderAdapter):
    _OAUTH_URL = "https://oauth2.googleapis.com/token"
    _SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"

    def __init__(self, client_id: str, client_secret: str, refresh_token: str):
        self._client_id = client_id
        self._client_secret = client_secret
        self._refresh_token = refresh_token
        self._cached_token: str = ""
        self._token_expires_at: float = 0.0

    async def _get_access_token(self) -> str:
        if self._cached_token and time.monotonic() < self._token_expires_at:
            return self._cached_token
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                self._OAUTH_URL,
                data={
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "refresh_token": self._refresh_token,
                    "grant_type": "refresh_token",
                },
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
        self._cached_token = data["access_token"]
        # Google tokens last 3600s; cache for 3500s to give a 100s buffer.
        self._token_expires_at = time.monotonic() + data.get("expires_in", 3600) - 100
        return self._cached_token

    async def send_email(self, to: str, subject: str, body: str, from_email: str) -> dict:
        msg = email.mime.text.MIMEText(body)
        msg["to"] = to
        msg["from"] = from_email
        msg["subject"] = subject
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

        token = await self._get_access_token()
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(
                    self._SEND_URL,
                    headers={"Authorization": f"Bearer {token}"},
                    json={"raw": raw},
                    timeout=30,
                )
                resp.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise RuntimeError(
                    f"Gmail send failed: HTTP {exc.response.status_code} — {exc.response.text[:200]}"
                ) from exc
            data = resp.json()
        message_id = data.get("id") or data.get("messageId", "")
        thread_id = data.get("threadId", "")
        return {"thread_id": thread_id, "message_id": message_id}


class MockGmailAdapter(EmailSenderAdapter):
    async def send_email(self, to: str, subject: str, body: str, from_email: str) -> dict:
        # Stable hash of recipient so repeated calls return the same IDs.
        _h = hashlib.md5(to.encode(), usedforsecurity=False).hexdigest()[:8]
        return {
            "thread_id": f"mock-thread-{_h}",
            "message_id": f"mock-msg-{_h}",
        }
