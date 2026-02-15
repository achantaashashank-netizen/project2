import asyncio
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.data.espn_news import get_injury_report, get_nba_news
from app.data.nba_stats import get_all_team_stats, get_current_standings
from app.predictor.bracket_engine import get_cached_prediction, get_prediction
from app.schemas import PredictRequest

app = FastAPI(
    title="NBA Playoff Bracket Predictor API",
    version="1.0.0",
    description="Live NBA stats + Claude-powered playoff bracket predictions",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def pretrain_ml_model():
    """Pre-train the ML model in the background on server startup."""
    async def _train():
        try:
            from app.ml.model_trainer import load_or_train_model
            print("[ML] Pre-training model on startup...")
            await asyncio.to_thread(load_or_train_model)
            print("[ML] Model ready.")
        except Exception as e:
            print(f"[ML] Warning: background pre-training failed: {e}")
    asyncio.create_task(_train())


@app.get("/")
async def root():
    return {"message": "NBA Playoff Bracket Predictor API", "docs": "/docs"}


@app.get("/api/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat() + "Z"}


@app.get("/api/standings")
async def standings():
    try:
        return await get_current_standings()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Failed to fetch standings: {e}")


@app.get("/api/team-stats")
async def team_stats():
    try:
        return await get_all_team_stats()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Failed to fetch team stats: {e}")


@app.get("/api/news")
async def news():
    try:
        articles, injuries = await asyncio.gather(
            get_nba_news(),
            get_injury_report(),
        )
        return {
            "articles": articles,
            "injuries": injuries,
            "fetched_at": datetime.utcnow().isoformat() + "Z",
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Failed to fetch news: {e}")


@app.post("/api/predict")
async def predict(request: PredictRequest):
    try:
        result = await get_prediction(force_refresh=request.force_refresh)
        return result
    except ValueError as e:
        raise HTTPException(status_code=502, detail=f"Claude returned invalid response: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {e}")


@app.get("/api/predict/cached")
async def predict_cached():
    cached = get_cached_prediction()
    if not cached:
        raise HTTPException(
            status_code=404,
            detail="No cached prediction available. Use POST /api/predict to generate one.",
        )
    return cached


from app.ml.ml_engine import get_cached_ml_prediction, get_ml_prediction


@app.post("/api/predict/ml")
async def predict_ml(request: PredictRequest):
    """ML + NLP based bracket prediction. Returns same schema as /api/predict."""
    try:
        result = await get_ml_prediction(force_refresh=request.force_refresh)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ML prediction failed: {e}")


@app.get("/api/predict/ml/cached")
async def predict_ml_cached():
    """Returns cached ML prediction if available."""
    cached = get_cached_ml_prediction()
    if not cached:
        raise HTTPException(
            status_code=404,
            detail="No cached ML prediction. Use POST /api/predict/ml to generate one.",
        )
    return cached
