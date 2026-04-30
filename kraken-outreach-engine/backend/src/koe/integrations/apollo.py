import httpx
from koe.integrations.base import ProspectingAdapter


class ApolloAdapter(ProspectingAdapter):
    BASE_URL = "https://api.apollo.io/v1"

    def __init__(self, api_key: str):
        self._api_key = api_key

    async def search_people(self, industries, revenue_bands, geographies, role_titles, max_results):
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/mixed_people/search",
                headers={"Cache-Control": "no-cache", "Content-Type": "application/json"},
                json={
                    "api_key": self._api_key,
                    "person_titles": role_titles,
                    "organization_industry_tag_ids": industries,
                    "person_locations": geographies,
                    "per_page": min(max_results, 100),
                    "page": 1,
                },
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
        people = data.get("people", [])
        return [_map_apollo_person(p) for p in people]


def _map_apollo_person(p: dict) -> dict:
    org = p.get("organization") or {}
    city = p.get("city", "")
    state = p.get("state", "")
    geography = f"{city}, {state}" if city or state else ""
    return {
        "company_name": org.get("name", ""),
        "company_domain": org.get("primary_domain", ""),
        "industry": org.get("industry", ""),
        "revenue_band": org.get("annual_revenue", ""),
        "geography": geography,
        "contact_name": p.get("name", ""),
        "contact_role": p.get("title", ""),
        "contact_email": p.get("email", ""),
        "linkedin_url": p.get("linkedin_url", ""),
        "source": "apollo",
        "source_metadata": {"apollo_id": p.get("id")},
    }


_MOCK_COMPANIES = [
    ("Apex Property Group", "apexpg.com"),
    ("Summit Realty Partners", "summitrp.com"),
    ("Cornerstone FM", "cornerstonefm.com"),
    ("Meridian Building Services", "meridianbs.com"),
    ("Crestwood Management", "crestwoodmgmt.com"),
    ("Pinnacle Asset Solutions", "pinnasset.com"),
    ("Horizon Property Services", "horizonps.com"),
]

_MOCK_ROLES = [
    "VP of Operations",
    "Director of Facilities",
    "Property Manager",
    "Chief Operating Officer",
    "Facilities Director",
]

_MOCK_FIRST = ["James", "Sarah", "Michael", "Lisa", "David", "Karen", "Robert"]
_MOCK_LAST = ["Johnson", "Williams", "Brown", "Davis", "Martinez", "Wilson", "Taylor"]
_MOCK_INDUSTRIES = [
    "Commercial Real Estate", "Property Management", "Facilities Management",
    "Hospitality", "Healthcare", "Financial Services",
]


class MockApolloAdapter(ProspectingAdapter):
    async def search_people(self, industries, revenue_bands, geographies, role_titles, max_results):
        results = []
        count = min(max_results, len(_MOCK_COMPANIES))
        for i in range(count):
            co_name, co_domain = _MOCK_COMPANIES[i]
            first = _MOCK_FIRST[i % len(_MOCK_FIRST)]
            last = _MOCK_LAST[i % len(_MOCK_LAST)]
            name = f"{first} {last}"
            results.append({
                "company_name": co_name,
                "company_domain": co_domain,
                "industry": industries[0] if industries else _MOCK_INDUSTRIES[0],
                "revenue_band": revenue_bands[0] if revenue_bands else "$10M-$50M",
                "geography": geographies[0] if geographies else "Austin, TX",
                "contact_name": name,
                "contact_role": role_titles[0] if role_titles else _MOCK_ROLES[0],
                "contact_email": f"{first.lower()}.{last.lower()}@{co_domain}",
                "linkedin_url": f"https://linkedin.com/in/{first.lower()}-{last.lower()}",
                "source": "apollo_mock",
                "source_metadata": {"mock": True},
            })
        return results
