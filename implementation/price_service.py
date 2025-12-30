"""
Metal Price Service - Fetches real-time metal prices from Metals.dev API.
Supports both precious and industrial metals.
"""

import os
import time
from datetime import datetime
from typing import Optional

import requests
from dotenv import load_dotenv

load_dotenv(override=True)

# Metals.dev API configuration
API_BASE_URL = "https://api.metals.dev/v1"
API_KEY = os.getenv("METALS_DEV_API_KEY", "")

# Cache configuration
CACHE_DURATION_SECONDS = 60  # 1 minute (API updates every 60 seconds)

# Metal symbols mapping (Metals.dev uses lowercase names)
METAL_SYMBOLS = {
    "gold": "gold",
    "silver": "silver",
    "platinum": "platinum",
    "palladium": "palladium",
    "copper": "copper",
    "aluminum": "aluminum",
    "zinc": "zinc",
    "nickel": "nickel",
    "lead": "lead",
    "tin": "tin",
}

# Price cache
_price_cache: dict = {}
_cache_timestamp: float = 0


def get_api_key() -> str:
    """Get the API key, with helpful error message if missing."""
    if not API_KEY:
        raise ValueError(
            "METALS_DEV_API_KEY not found in environment variables. "
            "Please add it to your .env file. "
            "Get a free API key at https://metals.dev"
        )
    return API_KEY


def fetch_prices_from_api() -> dict:
    """
    Fetch current metal prices from Metals.dev API.
    Returns prices in USD per troy ounce (precious) or per metric ton (industrial).
    """
    api_key = get_api_key()
    
    url = f"{API_BASE_URL}/latest"
    params = {
        "api_key": api_key,
        "currency": "USD",
        "unit": "toz",  # troy ounce for precious metals
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("status") != "success":
            error_msg = data.get("error") or data.get("message") or "Unknown error"
            print(f"API Response: {data}")  # Debug output
            raise ValueError(f"API error: {error_msg}")
        
        # Extract metal prices from response
        metals_data = data.get("metals", {})
        prices = {}
        
        for our_name, api_name in METAL_SYMBOLS.items():
            if api_name in metals_data:
                prices[our_name] = metals_data[api_name]
        
        return prices
    
    except requests.RequestException as e:
        raise ConnectionError(f"Failed to fetch prices: {e}")


def get_cached_prices() -> dict:
    """
    Get prices from cache if valid, otherwise fetch fresh prices.
    """
    global _price_cache, _cache_timestamp
    
    current_time = time.time()
    
    if _price_cache and (current_time - _cache_timestamp) < CACHE_DURATION_SECONDS:
        return _price_cache
    
    try:
        _price_cache = fetch_prices_from_api()
        _cache_timestamp = current_time
        return _price_cache
    except Exception as e:
        # Return cached data if available, even if stale
        if _price_cache:
            print(f"Using cached prices due to error: {e}")
            return _price_cache
        raise e


def get_metal_price(metal_name: str) -> Optional[float]:
    """
    Get the current price for a specific metal.
    
    Args:
        metal_name: Name of the metal (e.g., "gold", "copper")
    
    Returns:
        Price in USD, or None if not found
    """
    metal_lower = metal_name.lower()
    
    if metal_lower not in METAL_SYMBOLS:
        return None
    
    prices = get_cached_prices()
    return prices.get(metal_lower)


def get_all_prices() -> dict:
    """
    Get all current metal prices.
    
    Returns:
        Dictionary with metal names as keys and prices as values
    """
    prices = get_cached_prices()
    
    result = {}
    for name in METAL_SYMBOLS.keys():
        if name in prices:
            result[name.title()] = prices[name]
    
    return result


def format_price(price: float, metal_name: str) -> str:
    """
    Format a price for display with appropriate units.
    
    Precious metals: USD per troy ounce
    Industrial metals: USD per metric ton (but API returns per toz, so we show per oz for consistency)
    """
    precious_metals = {"gold", "silver", "platinum", "palladium"}
    metal_lower = metal_name.lower()
    
    if metal_lower in precious_metals:
        return f"${price:,.2f}/oz"
    else:
        # Industrial metals - show per unit from API
        return f"${price:,.4f}/oz"


def get_price_context() -> str:
    """
    Generate a context string with current prices for RAG injection.
    """
    try:
        prices = get_all_prices()
        
        if not prices:
            return "Current metal prices are temporarily unavailable."
        
        lines = ["Current Metal Prices (Live from Metals.dev):"]
        
        precious = ["Gold", "Silver", "Platinum", "Palladium"]
        industrial = ["Copper", "Aluminum", "Zinc", "Nickel", "Lead", "Tin"]
        
        lines.append("\nPrecious Metals:")
        for metal in precious:
            if metal in prices:
                lines.append(f"  - {metal}: {format_price(prices[metal], metal)}")
        
        lines.append("\nIndustrial Metals:")
        for metal in industrial:
            if metal in prices:
                lines.append(f"  - {metal}: {format_price(prices[metal], metal)}")
        
        lines.append(f"\n(Prices updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
        
        return "\n".join(lines)
    
    except Exception as e:
        return f"Current metal prices are temporarily unavailable: {str(e)}"


def get_prices_html() -> str:
    """
    Generate HTML formatted price display for Gradio UI.
    """
    try:
        prices = get_all_prices()
        
        if not prices:
            return "<p style='color: #ff6b6b;'>Prices temporarily unavailable</p>"
        
        html = "<div style='font-family: monospace;'>"
        html += "<h3 style='color: #ffd700; margin-bottom: 10px;'>💰 Precious Metals</h3>"
        
        precious = ["Gold", "Silver", "Platinum", "Palladium"]
        for metal in precious:
            if metal in prices:
                formatted = format_price(prices[metal], metal)
                html += f"<p style='margin: 5px 0;'><strong>{metal}:</strong> {formatted}</p>"
        
        html += "<h3 style='color: #c0c0c0; margin: 15px 0 10px 0;'>🔧 Industrial Metals</h3>"
        
        industrial = ["Copper", "Aluminum", "Zinc", "Nickel", "Lead", "Tin"]
        for metal in industrial:
            if metal in prices:
                formatted = format_price(prices[metal], metal)
                html += f"<p style='margin: 5px 0;'><strong>{metal}:</strong> {formatted}</p>"
        
        html += f"<p style='font-size: 0.8em; color: #888; margin-top: 15px;'>"
        html += f"Live prices from Metals.dev<br>Updated: {datetime.now().strftime('%H:%M:%S')}</p>"
        html += "</div>"
        
        return html
    
    except Exception as e:
        return f"<p style='color: #ff6b6b;'>Error: {str(e)}</p>"


# Demo/mock prices for testing without API key
def get_mock_prices() -> dict:
    """Return mock prices for testing/demo purposes."""
    return {
        "gold": 2650.00,
        "silver": 31.50,
        "platinum": 985.00,
        "palladium": 1025.00,
        "copper": 0.28,
        "aluminum": 0.08,
        "zinc": 0.09,
        "nickel": 0.52,
        "lead": 0.07,
        "tin": 0.90,
    }


def use_mock_prices():
    """Enable mock prices for demo/testing."""
    global _price_cache, _cache_timestamp
    _price_cache = get_mock_prices()
    _cache_timestamp = time.time() + 999999  # Never expire


if __name__ == "__main__":
    # Test the price service
    print("Testing Metal Price Service (Metals.dev)...")
    
    # Use mock prices if no API key
    if not API_KEY:
        print("No API key found, using mock prices for demo...")
        use_mock_prices()
    
    print("\n" + get_price_context())
    print("\n--- HTML Output ---")
    print(get_prices_html())
