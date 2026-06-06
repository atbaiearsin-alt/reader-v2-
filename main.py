import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import logging
from contextlib import asynccontextmanager

from openrouter import OpenRouterClient
from coingecko import CoinGeckoProvider

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize clients
openrouter_client = None
coingecko_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global openrouter_client, coingecko_client
    openrouter_client = OpenRouterClient(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        model=os.getenv("OPENROUTER_MODEL", "openrouter/auto")
    )
    coingecko_client = CoinGeckoProvider(
        api_key=os.getenv("COINGECKO_API_KEY")
    )
    logger.info("Trading AI Agent started")
    yield
    # Shutdown
    logger.info("Trading AI Agent shutdown")

app = FastAPI(
    title="Trading AI Agent",
    description="AI-powered trading assistant using OpenRouter and CoinGecko",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class HealthResponse(BaseModel):
    status: str
    version: str

class TradeAnalysisRequest(BaseModel):
    symbol: str
    timeframe: str = "1h"
    prompt: str = ""

class TradeAnalysisResponse(BaseModel):
    symbol: str
    analysis: str
    recommendation: str
    risk_level: str

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: list[ChatMessage]

# Routes
@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint"""
    return {"status": "ok", "version": "1.0.0"}

@app.post("/analyze", response_model=TradeAnalysisResponse)
async def analyze_trade(request: TradeAnalysisRequest):
    """Analyze a trading pair and provide AI recommendations"""
    try:
        # Get market data
        market_data = await coingecko_client.get_market_data(
            symbol=request.symbol,
            timeframe=request.timeframe
        )
        
        # Prepare prompt for AI
        prompt = f"""
        Analyze this trading data for {request.symbol}:
        {market_data}
        
        {request.prompt if request.prompt else 'Provide a brief technical analysis and trading recommendation.'}
        
        Include: analysis summary, buy/sell recommendation, and risk level (low/medium/high).
        """
        
        # Get AI analysis
        messages = [{"role": "user", "content": prompt}]
        response = await openrouter_client.chat(messages)
        
        analysis_text = response["choices"][0]["message"]["content"]
        
        return {
            "symbol": request.symbol,
            "analysis": analysis_text,
            "recommendation": "BUY" if "buy" in analysis_text.lower() else "SELL" if "sell" in analysis_text.lower() else "HOLD",
            "risk_level": "MEDIUM"
        }
    except Exception as e:
        logger.error(f"Error analyzing trade: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
async def chat(request: ChatRequest):
    """Chat with the trading AI"""
    try:
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        response = await openrouter_client.chat(messages)
        return {"response": response["choices"][0]["message"]["content"]}
    except Exception as e:
        logger.error(f"Error in chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/markets")
async def get_markets():
    """Get list of available trading coins"""
    try:
        markets = await coingecko_client.get_markets()
        return {"markets": markets}
    except Exception as e:
        logger.error(f"Error fetching markets: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
