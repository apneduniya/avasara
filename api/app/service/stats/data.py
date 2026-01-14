from typing import Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.repository.opportunity import OpportunityRepository
from infra.currency.converter import CurrencyConverter
from shared.utils.currency import CurrencyFormatter
from app.core.logging import logger


class StatsService:
    """
    Service class for managing statistics data.
    """
    
    def __init__(self):
        self.opportunity_repository = OpportunityRepository()
        self.currency_converter = CurrencyConverter()
        self.currency_formatter = CurrencyFormatter()
        
        logger.debug("Initialized StatsService")

    async def get_public_opportunities_stats(self, currency: str = "USD", session: AsyncSession | None = None) -> Dict:
        """Get public opportunities statistics (total value and count)."""
        currency_lower = currency.lower().strip()
        logger.info(f"Getting public opportunities stats for currency: {currency_lower.upper()}")
        
        await CurrencyFormatter.validate_currency(currency, self.currency_converter)
        
        try:
            # Get count of active opportunities within the session
            opportunity_count = await self.opportunity_repository.get_active_opportunities_count(session=session)
            
            # Get all opportunities with rewards within the same session
            rewards = await self.opportunity_repository.get_opportunities_with_rewards(session=session)
            
            total_value = 0.0
            # ... calculation logic ...
            for reward_amount, reward_currency in rewards:
                try:
                    converted_amount = await self.currency_converter.convert(
                        reward_amount,
                        reward_currency.lower().strip(),
                        currency_lower
                    )
                    total_value += converted_amount
                except Exception:
                    continue
            
            currency_symbol = self.currency_formatter.get_currency_symbol(currency_lower.upper())
            return {
                "total_opportunity_value": {
                    "symbol": currency_symbol,
                    "amount": int(round(total_value))
                },
                "opportunity_listed": opportunity_count
            }
            
        except Exception as e:
            logger.error(f"Error getting public opportunities stats: {e}", exc_info=True)
            raise
