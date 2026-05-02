from abc import ABC, abstractmethod


class ProspectingAdapter(ABC):
    @abstractmethod
    async def search_people(
        self,
        industries: list[str],
        revenue_bands: list[str],
        geographies: list[str],
        role_titles: list[str],
        max_results: int,
    ) -> list[dict]:
        """Return list of raw prospect dicts from the data source."""


class EmailVerificationAdapter(ABC):
    @abstractmethod
    async def verify_email(self, email: str) -> dict:
        """Return dict with keys: deliverable (bool), score (int 0-100), reason (str)."""


class EmailSenderAdapter(ABC):
    @abstractmethod
    async def send_email(
        self, to: str, subject: str, body: str, from_email: str
    ) -> dict:
        """Send an email. Returns dict with 'thread_id' (str) and 'message_id' (str)."""
