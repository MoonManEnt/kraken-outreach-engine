import pytest
from koe.integrations.apollo import ApolloAdapter, MockApolloAdapter
from koe.integrations.hunter import HunterAdapter, MockHunterAdapter


@pytest.mark.asyncio
async def test_mock_apollo_returns_prospects():
    adapter = MockApolloAdapter()
    results = await adapter.search_people(
        industries=["Commercial Real Estate"],
        revenue_bands=["$10M-$50M"],
        geographies=["Austin, TX"],
        role_titles=["VP of Operations", "Director of Facilities"],
        max_results=5,
    )
    assert len(results) == 5
    for p in results:
        assert "company_name" in p
        assert "contact_name" in p
        assert "company_domain" in p
        assert "contact_email" in p


@pytest.mark.asyncio
async def test_mock_hunter_verifies_email():
    adapter = MockHunterAdapter()
    result = await adapter.verify_email("test@example.com")
    assert result["deliverable"] in (True, False)
    assert "score" in result


@pytest.mark.asyncio
async def test_mock_hunter_bad_email_not_deliverable():
    adapter = MockHunterAdapter()
    result = await adapter.verify_email("bad_test@example.com")
    assert result["deliverable"] is False
