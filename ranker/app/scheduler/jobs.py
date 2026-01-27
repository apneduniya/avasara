"""
Background jobs for the trending scheduler.
"""

import asyncio
import logging

from app.service.trending.service import TrendingService

logger = logging.getLogger(__name__)


def update_recent_trending_scores() -> None:
    """Update trending scores for recent opportunities."""
    logger.info("🔄 Starting recent trending scores update")
    
    try:
        asyncio.run(_update_recent_trending_scores())
    except Exception as e:
        logger.error(f"❌ Recent trending update failed: {e}", exc_info=True)


async def _update_recent_trending_scores() -> None:
    """Internal async function for recent updates."""
    try:
        trending_service = TrendingService()
        updated_count = await trending_service.update_recent_opportunities(hours=24)
        logger.info(f"✅ Updated trending scores for {updated_count} recent opportunities")
    except Exception as e:
        logger.error(f"❌ Error in recent trending update: {e}", exc_info=True)
        raise


def full_trending_recalculation() -> None:
    """Full trending score recalculation for all opportunities."""
    logger.info("🔄 Starting full trending recalculation")
    
    try:
        asyncio.run(_full_trending_recalculation())
    except Exception as e:
        logger.error(f"❌ Full trending recalculation failed: {e}", exc_info=True)


async def _full_trending_recalculation() -> None:
    """Internal async function for full recalculation."""
    try:
        trending_service = TrendingService()
        updated_count = await trending_service.update_all_opportunities()
        logger.info(f"✅ Full recalculation completed for {updated_count} opportunities")
    except Exception as e:
        logger.error(f"❌ Error in full trending recalculation: {e}", exc_info=True)
        raise
