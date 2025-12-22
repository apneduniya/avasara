"""
Currency Formatter Utility

Provides consistent formatting for currency amounts and symbols.
Handles both fiat currencies (with symbols) and cryptocurrencies (with codes).
"""

from typing import Optional
from app.core.logging import logger
from app.utils.currency_converter import CurrencyConverter


class CurrencyFormatter:
    """
    Static utility class for formatting currency amounts and symbols.
    """
    
    # Mapping of currency codes to symbols
    CURRENCY_SYMBOLS = {
        # Major fiat currencies
        "USD": "$",
        "INR": "₹",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
        "AUD": "A$",
        "CAD": "C$",
        "SGD": "S$",
        "CNY": "¥",
        "BRL": "R$",
        "MXN": "MX$",
        "KRW": "₩",
        "CHF": "CHF",
        "NZD": "NZ$",
        "HKD": "HK$",
        "SEK": "kr",
        "NOK": "kr",
        "DKK": "kr",
        # Add more fiat currencies as needed
    }
    
    # Cryptocurrencies (displayed with code, not symbol)
    CRYPTO_CURRENCIES = {
        "BTC", "ETH", "SOL", "USDC", "USDT", "USDS", "BNB", 
        "ADA", "DOT", "AVAX", "MATIC", "LINK", "UNI", "AAVE",
        "BONK", "JITOSL", "BSOL", "MSOL", "XRP", "LTC", "BCH",
        "DOGE", "SHIB", "ATOM", "FTM", "ALGO", "XTZ", "NEAR"
        # Add more crypto currencies as needed
    }
    
    @staticmethod
    def get_currency_symbol(currency: str) -> str:
        """
        Get the symbol for a currency code.
        
        Args:
            currency: Currency code (e.g., 'USD', 'USDC', 'SOL')
            
        Returns:
            Currency symbol (e.g., '$') or currency code for crypto
            
        Example:
            >>> CurrencyFormatter.get_currency_symbol("USD")
            "$"
            >>> CurrencyFormatter.get_currency_symbol("USDC")
            "USDC"
        """
        currency_upper = currency.upper().strip()
        
        # Check if it's a cryptocurrency (return code instead of symbol)
        if currency_upper in CurrencyFormatter.CRYPTO_CURRENCIES:
            return currency_upper
        
        # Check if we have a symbol for this fiat currency
        if currency_upper in CurrencyFormatter.CURRENCY_SYMBOLS:
            return CurrencyFormatter.CURRENCY_SYMBOLS[currency_upper]
        
        # Fallback: return the currency code itself
        logger.debug(f"No symbol found for {currency}, using code")
        return currency_upper
    
    @staticmethod
    def is_crypto_currency(currency: str) -> bool:
        """
        Check if a currency is a cryptocurrency.
        
        Args:
            currency: Currency code
            
        Returns:
            True if cryptocurrency, False if fiat
        """
        return currency.upper().strip() in CurrencyFormatter.CRYPTO_CURRENCIES
    
    @staticmethod
    def format_amount(amount: float, currency: str) -> str:
        """
        Format an amount with currency symbol/code.
        
        Args:
            amount: Amount to format
            currency: Currency code
            
        Returns:
            Formatted string (e.g., "₹1,000" or "750 USDC")
            
        Example:
            >>> CurrencyFormatter.format_amount(1000, "INR")
            "₹1,000"
            >>> CurrencyFormatter.format_amount(750, "USDC")
            "750 USDC"
        """
        currency_upper = currency.upper().strip()
        symbol = CurrencyFormatter.get_currency_symbol(currency)
        
        # Format number with thousand separators (rounded, no decimals)
        formatted_amount = f"{amount:,.0f}"
        
        # Crypto: put code after amount (e.g., "750 USDC")
        if CurrencyFormatter.is_crypto_currency(currency):
            return f"{formatted_amount} {symbol}"
        
        # Fiat: put symbol before amount (e.g., "$5,000")
        return f"{symbol} {formatted_amount}"
    
    @staticmethod
    def format_with_conversion(
        original_amount: float,
        original_currency: str,
        converted_amount: float,
        converted_currency: str
    ) -> str:
        """
        Format amount with conversion info (original + converted).
        
        If currencies are the same, shows only the original.
        If different, shows: "original (~converted)"
        
        Args:
            original_amount: Original amount
            original_currency: Original currency code
            converted_amount: Converted amount
            converted_currency: Converted currency code
            
        Returns:
            Formatted string with conversion
            
        Example:
            >>> CurrencyFormatter.format_with_conversion(750, "USDC", 63375, "INR")
            "₹63,375"
            >>> CurrencyFormatter.format_with_conversion(5000, "USD", 5000, "USD")
            "$5,000"
        """
        orig_curr_upper = original_currency.upper().strip()
        conv_curr_upper = converted_currency.upper().strip()
        
        # Same currency - show only original
        if orig_curr_upper == conv_curr_upper:
            return CurrencyFormatter.format_amount(original_amount, original_currency)
        
        converted_str = CurrencyFormatter.format_amount(converted_amount, converted_currency)
        
        return converted_str
    
    @staticmethod
    def format_range(
        min_amount: Optional[float],
        max_amount: Optional[float],
        currency: str
    ) -> str:
        """
        Format a currency range.
        
        Args:
            min_amount: Minimum amount (optional)
            max_amount: Maximum amount (optional)
            currency: Currency code
            
        Returns:
            Formatted range string
            
        Example:
            >>> CurrencyFormatter.format_range(1000, 5000, "USD")
            "$1,000 - $5,000"
            >>> CurrencyFormatter.format_range(None, 5000, "USD")
            "Up to $5,000"
            >>> CurrencyFormatter.format_range(1000, None, "USDC")
            "From 1,000 USDC"
        """
        if min_amount is not None and max_amount is not None:
            min_str = CurrencyFormatter.format_amount(min_amount, currency)
            max_str = CurrencyFormatter.format_amount(max_amount, currency)
            return f"{min_str} - {max_str}"
        elif max_amount is not None:
            max_str = CurrencyFormatter.format_amount(max_amount, currency)
            return f"Up to {max_str}"
        elif min_amount is not None:
            min_str = CurrencyFormatter.format_amount(min_amount, currency)
            return f"From {min_str}"
        else:
            return "Amount not specified"
    
    @staticmethod
    async def validate_currency(currency: str, currency_converter: CurrencyConverter) -> None:
        """
        Validate that a currency is supported by checking if exchange rates are available.
        
        This is a static method that can be used anywhere to validate currency codes.
        
        Args:
            currency: Currency code to validate (e.g., 'USD', 'INR', 'EUR', 'SOL', 'USDC')
            currency_converter: Instance of CurrencyConverter to check exchange rates
            
        Raises:
            ValueError: If currency is not supported/available
            
        Example:
            >>> converter = CurrencyConverter()
            >>> await CurrencyFormatter.validate_currency("USD", converter)  # Always valid
            >>> await CurrencyFormatter.validate_currency("INR", converter)  # Valid if supported
            >>> await CurrencyFormatter.validate_currency("INVALID", converter)  # Raises ValueError
        """
        currency_lower = currency.lower().strip()
        
        # USD is always supported (it's the base currency)
        if currency_lower == "usd":
            return
        
        try:
            # Try to get exchange rate from USD to target currency
            # This will fail if the currency is not supported
            await currency_converter.get_exchange_rate("usd", currency_lower)
            logger.debug(f"Currency {currency_lower.upper()} is valid and supported")
        except ValueError as e:
            # Currency not found in exchange rates - not supported
            logger.warning(f"Currency {currency_lower.upper()} is not supported: {e}")
            raise ValueError(
                f"Currency '{currency.upper()}' is not supported or not available. "
                f"Please use a valid currency code (e.g., USD, INR, EUR, SOL, USDC)."
            )
        except Exception as e:
            # Other errors (network, API issues) - log but still raise as unsupported
            logger.error(f"Error validating currency {currency_lower.upper()}: {e}")
            raise ValueError(
                f"Unable to validate currency '{currency.upper()}'. "
                f"Please ensure the currency code is correct and try again later."
            )
