#!/usr/bin/env python3
"""
Script to populate slugs for existing opportunities that don't have one.
"""

import asyncio
import sys
from pathlib import Path
from typing import cast

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import select, or_
from infra.postgres.session import get_db_session
from shared.models.opportunity import OpportunityOrm
from shared.utils.slug import generate_slug


async def populate_opportunity_slugs():
    """Populate slugs for opportunities that don't have one."""
    print("🚀 Starting slug population for opportunities...")
    
    async with get_db_session() as session:
        # 1. Fetch opportunities without slugs
        # We also check for empty strings just in case
        stmt = select(OpportunityOrm).where(
            or_(OpportunityOrm.slug.is_(None), OpportunityOrm.slug == "")
        )
        result = await session.execute(stmt)
        opportunities = result.scalars().all()
        
        if not opportunities:
            print("✅ No opportunities found without slugs.")
            return

        print(f"📦 Found {len(opportunities)} opportunities needing slugs.")
        
        # To avoid collisions, we need to track both:
        # 1. Slugs already in the database
        # 2. Slugs we've assigned in this run
        assigned_slugs = set()
        
        # Fetch all existing slugs from DB
        print("🔍 Fetching existing slugs to avoid collisions...")
        existing_slugs_stmt = select(OpportunityOrm.slug).where(OpportunityOrm.slug.isnot(None))
        existing_slugs_result = await session.execute(existing_slugs_stmt)
        assigned_slugs.update(existing_slugs_result.scalars().all())
        
        count = 0
        updated_count = 0
        
        for opp in opportunities:
            count += 1
            
            # Generate base slug from title
            base_slug = generate_slug(cast(str, opp.title))
            if not base_slug:
                print(f"⚠️  Could not generate slug for opportunity ID {opp.id} (Title: '{opp.title}')")
                continue
                
            # Handle uniqueness
            slug = base_slug
            counter = 1
            
            # Check against assigned_slugs (which includes DB slugs + our current run)
            while slug in assigned_slugs:
                slug = f"{base_slug}-{counter}"
                counter += 1
            
            # Update slug and track it
            setattr(opp, 'slug', slug)
            assigned_slugs.add(slug)
            updated_count += 1
            
            if count % 50 == 0:
                print(f"  Processed {count}/{len(opportunities)}...")
        
        # committing is handled by get_db_session context manager
        print(f"✨ Successfully updated slugs for {updated_count} opportunities.")


if __name__ == "__main__":
    try:
        asyncio.run(populate_opportunity_slugs())
    except KeyboardInterrupt:
        print("\n🛑 Script interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
