import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
import logging

logger = logging.getLogger(__name__)

class CoinGeckoProvider:
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.client = httpx.AsyncClient()
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential())
    async def get_market_data(self, symbol: str, timeframe: str = "1h", limit: int = 100):
        """Fetch OHLCV data from CoinGecko"""
        try:
            # Convert symbol to coin ID
            coin_id = symbol.lower()
            
            # Get market chart data
            url = f"{self.BASE_URL}/coins/{coin_id}/market_chart"
            params = {
                "vs_currency": "usd",
                "days": "1" if timeframe == "1h" else "7" if timeframe == "1d" else "30",
                "interval": "hourly" if timeframe == "1h" else "daily"
            }
            
            if self.api_key:
                params["x_cg_pro_api_key"] = self.api_key
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            prices = data.get("prices", [])
            volumes = data.get("total_volumes", [])
            market_caps = data.get("market_caps", [])
            
            if not prices:
                raise ValueError(f"No data available for {symbol}")
            
            # Format data
            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "latest_price": float(prices[-1][1]),
                "high_24h": max(float(p[1]) for p in prices),
                "low_24h": min(float(p[1]) for p in prices),
                "volume": float(volumes[-1][1]) if volumes else 0,
                "market_cap": float(market_caps[-1][1]) if market_caps else 0,
                "candles": len(prices)
            }
        except Exception as e:
            logger.error(f"Error fetching market data: {str(e)}")
            raise
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential())
    async def get_markets(self, limit: int = 20):
        """Get top trading coins by market cap"""
        try:
            url = f"{self.BASE_URL}/coins/markets"
            params = {
                "vs_currency": "usd",
                "order": "market_cap_desc",
                "per_page": limit,
                "page": 1,
                "sparkline": False
            }
            
            if self.api_key:
                params["x_cg_pro_api_key"] = self.api_key
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            coins = response.json()
            
            return [
                {
                    "symbol": c["symbol"].upper(),
                    "price": float(c["current_price"] or 0),
                    "market_cap": float(c["market_cap"] or 0)
                }
                for c in coins
            ]
        except Exception as e:
            logger.error(f"Error fetching markets: {str(e)}")
            raise
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()
