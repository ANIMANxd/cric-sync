import os
import logging
import re
import warnings
from typing import List, Dict

import joblib
import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq
from pydantic import BaseModel
from fastembed import TextEmbedding
from supabase import Client, create_client

# Mute the scikit-learn feature names warning
warnings.filterwarnings("ignore", message="X does not have valid feature names")

load_dotenv(override=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info("SUPABASE_URL = %s", os.environ.get("SUPABASE_URL", "NOT SET"))
logger.info("GROQ_API_KEY = %s...", os.environ.get("GROQ_API_KEY", "NOT SET")[:8] if os.environ.get("GROQ_API_KEY") else "NOT SET")

# ---------------------------------------------------------------------------
# ML Model Integration
# ---------------------------------------------------------------------------
try:
    # Point this directly to your uploaded .pkl file
    rf_model = joblib.load('ipl_rf_model.pkl')
    logger.info("✅ Random Forest Predictor Loaded Successfully!")
except Exception as e:
    rf_model = None
    logger.warning("⚠️ Could not load RF model. Place 'ipl_rf_model.pkl' in the root directory.")

# TODO: Update these integers to match the exact LabelEncoder mappings from your notebook
TEAM_MAPPING = {
    "chennai super kings": 0,
    "delhi capitals": 1,
    "gujarat titans": 2,
    "kolkata knight riders": 3,
    "lucknow super giants": 4,
    "mumbai indians": 5,
    "punjab kings": 6,
    "rajasthan royals": 7,
    "royal challengers bengaluru": 8,
    "sunrisers hyderabad": 9
}

# Acronym mapping for natural chat (e.g., "RCB", "CSK")
ACRONYMS = {
    "csk": "chennai super kings",
    "dc": "delhi capitals",
    "gt": "gujarat titans",
    "kkr": "kolkata knight riders",
    "lsg": "lucknow super giants",
    "mi": "mumbai indians",
    "pbks": "punjab kings",
    "rr": "rajasthan royals",
    "rcb": "royal challengers bengaluru",
    "srh": "sunrisers hyderabad"
}

def get_ml_prediction(message: str) -> str:
    """Intercepts the chat message, extracts teams, and runs the RF model."""
    if not rf_model:
        return ""

    msg_lower = message.lower()
    
    # Intent detection
    if not any(word in msg_lower for word in ["win", "predict", "vs", "versus", "beat"]):
        return ""

    found_teams = []
    
    # Check for full names
    for team, t_id in TEAM_MAPPING.items():
        if team in msg_lower:
            found_teams.append((team, t_id))
            
    # Check for acronyms
    for acr, full_name in ACRONYMS.items():
        # regex to match whole words only so "mi" doesn't trigger on "might"
        if re.search(r'\b' + acr + r'\b', msg_lower) and full_name not in [t[0] for t in found_teams]:
            found_teams.append((full_name, TEAM_MAPPING[full_name]))

    if len(found_teams) == 2:
        team1_name, team1_id = found_teams[0]
        team2_name, team2_id = found_teams[1]
        
        # Format the features EXACTLY as your featured_data_final.csv expects:
        # [team1, team2, venue, season, team1_h2h, team2_h2h, team1_recent, team2_recent, team1_win_pct, team2_win_pct]
        
        venue_id = 15 # Default/Neutral venue encoded ID
        season = 2026
        
        # For the demo, we use static averages for the rolling momentum stats.
        mock_features = np.array([[team1_id, team2_id, venue_id, season, 0.5, 0.5, 1, 1, 0.55, 0.50]])
        
        prediction = rf_model.predict(mock_features)[0]
        
        winner = team1_name.title() if prediction == 1 else team2_name.title()
        return f"SYSTEM INSTRUCTION: The user is asking for a prediction. Your integrated Random Forest Machine Learning model has predicted that {winner} will win the match between {team1_name.title()} and {team2_name.title()}. Tell the user this prediction confidently."
    
    return ""

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str
    history: List[Dict[str, str]] = []

class ChatResponse(BaseModel):
    reply: str

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="CricBot - RAG + ML Predictor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Clients (lazy-loaded)
# ---------------------------------------------------------------------------
_embedder: TextEmbedding | None = None
_supabase: Client | None = None
_groq: Groq | None = None

def get_embedder() -> TextEmbedding:
    global _embedder
    if _embedder is None:
        logger.info("Loading fastembed model (BGE-small) ...")
        _embedder = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
    return _embedder

def get_supabase() -> Client:
    global _supabase
    if _supabase is None:
        url = os.environ["SUPABASE_URL"]
        key = os.environ["SUPABASE_KEY"]
        _supabase = create_client(url, key)
    return _supabase

def get_groq() -> Groq:
    global _groq
    if _groq is None:
        _groq = Groq(api_key=os.environ["GROQ_API_KEY"])
    return _groq

# ---------------------------------------------------------------------------
# Vector search
# ---------------------------------------------------------------------------
def search_knowledge(query: str, top_k: int = 5) -> List[Dict]:
    embedder = get_embedder()
    supabase = get_supabase()

    embedding: np.ndarray = list(embedder.query_embed(query))[0]  # shape (384,)
    embedding_list = embedding.tolist()

    resp = supabase.rpc(
        "match_cricket_knowledge",
        {
            "query_embedding": embedding_list,
            "match_threshold": -1.0,
            "match_count": top_k,
        },
    ).execute()

    logger.info("Vector search returned %d docs", len(resp.data))
    return resp.data  # list of {"id": ..., "content": ..., "similarity": ...}

# ---------------------------------------------------------------------------
# Seed endpoint
# ---------------------------------------------------------------------------
@app.post("/api/seed", include_in_schema=False)
def seed_embeddings():
    supabase = get_supabase()
    embedder = get_embedder()

    resp = supabase.table("cricket_knowledge").select("id, content").is_("embedding", "null").execute()
    rows = resp.data
    if not rows:
        return {"seeded": 0}

    texts = [r["content"] for r in rows]
    embeddings = [emb.tolist() for emb in embedder.embed(texts)]

    for row, emb in zip(rows, embeddings):
        supabase.table("cricket_knowledge").update({"embedding": emb}).eq("id", row["id"]).execute()

    logger.info("Seeded %d embeddings", len(rows))
    return {"seeded": len(rows)}

# ---------------------------------------------------------------------------
# Main chat endpoint
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are CricBot, an elite cricket analyst AI. "
    "Use the provided context to answer the user's questions. "
    "If a Random Forest prediction is provided in the context, present it to the user as your own data-driven analysis. "
    "Be concise, conversational, and highly knowledgeable."
)

@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        # 1. Run the ML Prediction Check
        ml_prediction_context = get_ml_prediction(req.message)

        # 2. Run the standard Vector Search
        context_docs = search_knowledge(req.message)
        vector_context = "\n\n".join(
            f"[{d.get('similarity', 0):.2f}] {d['content']}" for d in context_docs
        ) if context_docs else "No specific historical database facts found."

        # 3. Combine both intel sources
        combined_context = f"{ml_prediction_context}\n\nHistorical Context:\n{vector_context}"

        # 4. Construct the prompt with MEMORY (History)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        
        # Inject the past conversation history using bracket notation
        for past_msg in req.history:
            messages.append({
                "role": past_msg["role"], 
                "content": past_msg["content"]
            })
            
        # Add the current question with the hidden data context
        messages.append({
            "role": "user",
            "content": f"Context data to use if needed:\n{combined_context}\n\nUser Question: {req.message}",
        })

        groq = get_groq()
        completion = groq.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            temperature=0.3,
            max_tokens=512,
        )

        reply = completion.choices[0].message.content
        return ChatResponse(reply=reply)

    except Exception as exc:
        logger.exception("Chat error")
        raise HTTPException(status_code=500, detail=str(exc))

# ---------------------------------------------------------------------------
# Health-check
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)