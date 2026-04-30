"""
Run: python -m koe.db.seed
Seeds one VPG ICP definition (Commercial Real Estate — Austin TX).
"""
import asyncio
import uuid
from koe.db.session import AsyncSessionLocal
from koe.db.models import ICPDefinition


SEED_ICP = ICPDefinition(
    id=str(uuid.uuid4()),
    name="CRE — Austin TX — Operations Leaders",
    industry_filters={"values": ["Commercial Real Estate", "Property Management", "Facilities Management"]},
    revenue_band_filters={"values": ["$10M-$50M", "$50M-$250M"]},
    geography_filters={"values": ["Austin, TX", "San Antonio, TX", "Houston, TX"]},
    role_title_filters={
        "values": [
            "VP of Operations",
            "Director of Facilities",
            "Property Manager",
            "Chief Operating Officer",
            "Facilities Director",
        ]
    },
    active=True,
)


async def run_seed():
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        existing = (
            await session.execute(
                select(ICPDefinition).where(ICPDefinition.name == SEED_ICP.name)
            )
        ).scalar_one_or_none()
        if existing:
            print("ICP already seeded.")
            return
        session.add(SEED_ICP)
        await session.commit()
        print(f"Seeded ICP: {SEED_ICP.name} ({SEED_ICP.id})")


if __name__ == "__main__":
    asyncio.run(run_seed())
