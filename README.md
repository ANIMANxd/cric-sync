# CricBot - Cricket Fan Engagement Chatbot

A comprehensive cricket fan engagement chatbot that combines Retrieval-Augmented Generation (RAG), machine learning-based match prediction, and conversational AI powered by Groq's LLM.

## Project Overview

CricBot is a full-stack web application designed to engage cricket fans through an intelligent conversational interface. The application features:

- Vector-based semantic search over cricket knowledge
- Real-time match prediction using Random Forest ML model
- Multi-turn conversation history tracking
- Voice input and text-to-speech capabilities
- RAG (Retrieval-Augmented Generation) architecture

## Architecture

### Backend (main.py)

The backend is built with FastAPI and provides the core chatbot intelligence:

**Key Components:**

1. **Machine Learning Integration**
   - Random Forest predictor (`ipl_rf_model.pkl`) for IPL match predictions
   - Supports team name variations (full names and acronyms like CSK, RCB, MI)
   - Intent detection based on keywords: "win", "predict", "vs", "versus", "beat"
   - Feature extraction for team matchups, venue, season, and historical statistics

2. **Vector Search (RAG)**
   - Supabase as vector database with pgvector extension
   - Fastembed model (BAAI/bge-small-en-v1.5) for embeddings
   - Semantic search over cricket knowledge base
   - Returns top-k relevant documents based on similarity scores

3. **LLM Integration**
   - Groq API with Llama 3.1 8B Instant model
   - System prompt design for cricket analyst persona
   - Combines ML predictions with vector search context
   - Supports conversation history for multi-turn interactions
   - Temperature: 0.3 for focused, knowledgeable responses

4. **API Endpoints**
   - `POST /api/chat` - Main chat endpoint accepting message and history
   - `POST /api/seed` - Initializes embeddings for cricket knowledge
   - `GET /api/health` - Health check endpoint

**CORS Configuration:** Enabled for all origins to support frontend requests.

### Frontend (index.html, app.js, style.css)

Interactive web interface for user engagement:

**HTML Structure (index.html):**
- Floating chat widget with header, message area, and input controls
- Voice input button with listening indicator
- Send button for text messages
- Accessible UI with ARIA labels

**JavaScript Logic (app.js):**
- Chat message management and DOM manipulation
- Speech Recognition API for voice input (supports webkit and standard implementations)
- Web Speech Synthesis API for text-to-speech output
- Conversation history tracking (stores last 6 messages / 3 interactions)
- Error handling and user feedback
- Chat minimize/expand toggle functionality
- Auto-scroll to latest messages

**CSS Styling (style.css):**
- Dark theme with teal/slate color scheme
- Responsive chat bubble design
- Message differentiation between user and bot
- Custom scrollbar styling
- Typing indicator animation
- Smooth transitions and hover effects

### Database (schema.sql)

Supabase PostgreSQL schema for vector storage:

**Tables:**
- `cricket_knowledge` - Main knowledge base with ID, content, and 384-dimensional embeddings

**Functions:**
- `match_cricket_knowledge()` - RPC function for cosine similarity search with threshold filtering

**Indexes:**
- IVFFlat index on embeddings for fast approximate nearest-neighbor search (lists=100)

**Seeded Data:** 20+ cricket facts covering:
- World Cup history and statistics
- Individual batting records (ODI, Test)
- IPL information and records
- Cricket terminology and rules
- Notable performances and milestones

## Setup and Installation

### Prerequisites

- Python 3.8+
- Node.js (optional, for frontend serving)
- Supabase account with database access
- Groq API key
- Random Forest model file: `ipl_rf_model.pkl`

### Backend Setup

1. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/Scripts/activate  # Windows
   # or
   source venv/bin/activate      # Linux/Mac
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment Configuration**
   Create a `.env` file in the root directory:
   ```
   SUPABASE_URL=your_supabase_url
   SUPABASE_KEY=your_supabase_key
   GROQ_API_KEY=your_groq_api_key
   ```

4. **Database Setup**
   - Execute `schema.sql` in Supabase SQL Editor
   - This creates the cricket_knowledge table, pgvector extension, and seed data

5. **Run Backend**
   ```bash
   python main.py
   ```
   - Backend starts on `http://localhost:8000`
   - Swagger docs available at `http://localhost:8000/docs`

### Frontend Setup

1. **Update API URL (app.js)**
   - Default: `http://localhost:8000`
   - For production: Update `API_BASE` to your Render/ngrok deployment URL

2. **Serve Frontend**
   ```bash
   # Python
   python -m http.server 3000
   
   # or Node.js
   npx http-server -p 3000
   ```
   - Open `http://localhost:3000` in browser

## Configuration

### Team Mappings (main.py)

**Full Name to ID Mapping:**
- Chennai Super Kings: 0
- Delhi Capitals: 1
- Gujarat Titans: 2
- Kolkata Knight Riders: 3
- Lucknow Super Giants: 4
- Mumbai Indians: 5
- Punjab Kings: 6
- Rajasthan Royals: 7
- Royal Challengers Bengaluru: 8
- Sunrisers Hyderabad: 9

**Acronym Support:** CSK, DC, GT, KKR, LSG, MI, PBKS, RR, RCB, SRH

Note: Team IDs should match the encodings from your Random Forest model training data.

### ML Model Requirements

**Feature Vector Format** (10 features):
1. Team 1 ID
2. Team 2 ID
3. Venue ID
4. Season
5. Team 1 H2H wins
6. Team 2 H2H wins
7. Team 1 recent form (1 = good, 0 = poor)
8. Team 2 recent form
9. Team 1 win percentage
10. Team 2 win percentage

Current defaults use mock values for demo purposes. Update with real statistical data for production.

### LLM Configuration

- **Model:** Llama 3.1 8B Instant
- **Temperature:** 0.3 (focused responses)
- **Max Tokens:** 512
- **System Prompt:** Cricket analyst persona with context injection

### Speech Recognition

- Supports both standard and webkit implementations
- Language: English (US)
- Continuous: Disabled
- Interim Results: Disabled

## API Usage Examples

### Chat Endpoint

**Request:**
```json
POST /api/chat
{
  "message": "Who will win between CSK and RCB?",
  "history": [
    {"role": "user", "content": "Tell me about IPL"},
    {"role": "assistant", "content": "The IPL..."}
  ]
}
```

**Response:**
```json
{
  "reply": "Based on our data-driven analysis, Royal Challengers Bengaluru will win the match between Chennai Super Kings and Royal Challengers Bengaluru..."
}
```

### Seed Endpoint

**Request:**
```
POST /api/seed
```

**Response:**
```json
{
  "seeded": 20
}
```

Generates and stores embeddings for all unprocessed cricket knowledge entries.

### Health Check

**Request:**
```
GET /api/health
```

**Response:**
```json
{
  "status": "ok"
}
```

## Dependencies

### Python Requirements

- `fastapi>=0.110.0` - Web framework
- `uvicorn[standard]>=0.29.0` - ASGI server
- `groq>=0.9.0` - Groq API client
- `supabase>=2.5.0` - Supabase Python client
- `fastembed>=0.4.0` - Text embedding model
- `pydantic>=2.7.0` - Data validation
- `python-dotenv>=1.0.0` - Environment configuration
- `numpy>=1.26.0` - Numerical computing
- `joblib` - Model persistence

### Frontend Dependencies

- Modern browser with ES6+ support
- Web Speech API support (Chrome, Edge, Safari)
- Speech Synthesis API (all modern browsers)

## Key Features

### 1. Multi-Turn Conversation

The chatbot maintains conversation history (last 3 interactions) to provide contextual responses. Each user message and bot reply are stored and passed to the LLM for coherent multi-turn interactions.

### 2. ML-Powered Predictions

When users ask about match outcomes with team names:
- System detects intent through keyword matching
- Extracts team information from user input
- Runs Random Forest model with feature vectors
- Returns prediction as part of LLM context

### 3. RAG Implementation

Questions trigger semantic search:
- User query is embedded using fastembed
- Vector search finds top-5 similar documents
- Retrieved documents provided as context to LLM
- Similarity scores included in context

### 4. Voice Interaction

Users can:
- Click voice button to start listening
- Speech recognized and auto-sent
- Bot responses spoken aloud via TTS
- Visual feedback during listening

### 5. Responsive UI

- Minimizable chat widget
- Auto-scrolling message area
- Typing indicator for bot responses
- Mobile-friendly design
- Dark theme for extended use

## Project Files

```
cric-sync/
├── main.py              # FastAPI backend with RAG, ML, and LLM integration
├── app.js               # Frontend chat logic, voice I/O, message handling
├── index.html           # Chat widget HTML structure
├── style.css            # UI styling and animations
├── schema.sql           # Supabase database setup and seed data
├── requirements.txt     # Python dependencies
├── README.md            # This file
└── ipl_rf_model.pkl     # Random Forest model (to be added)
```

## Workflow

1. **User sends message** (text or voice)
2. **Frontend forwards to `/api/chat`** with message and history
3. **Backend processes:**
   - Extracts ML prediction context if applicable
   - Searches knowledge base using vector embeddings
   - Combines contexts (ML + vector search)
   - Injects conversation history
   - Calls Groq LLM with full context
4. **LLM generates response** integrating all context sources
5. **Response returned to frontend** and spoken aloud
6. **History updated** for next interaction

## Logging

Backend logging configured at INFO level:
- Environment variable validation
- Model loading status
- Vector search result counts
- Error tracking and exceptions
- Request processing details

## Error Handling

- HTTP 500 responses for backend errors
- Frontend error messages displayed to user
- Speech recognition errors caught and reported
- Missing environment variables logged at startup
- ML model loading failures handled gracefully

## Future Enhancements

- Persistent message history (database storage)
- User authentication and personalization
- Multi-language support
- Advanced ML features (venue analysis, player statistics)
- Real-time match data integration
- Cached embeddings for faster searches
- Rate limiting and usage analytics
- Mobile app version

## Troubleshooting

### Model Not Loading
- Ensure `ipl_rf_model.pkl` is in project root
- Check joblib version compatibility
- Verify model was trained with compatible scikit-learn version

### Vector Search Returns No Results
- Run `/api/seed` endpoint to generate embeddings
- Verify Supabase connection credentials in `.env`
- Check pgvector extension is enabled in Supabase

### Voice Recognition Not Working
- Verify browser support (Chrome, Edge, Safari)
- Check microphone permissions granted
- Ensure HTTPS or localhost (required for Web Speech API)

### LLM Responses Timing Out
- Increase `max_tokens` parameter
- Reduce context size by limiting history
- Check Groq API rate limits

## License

Project structure and implementation based on cricket fan engagement patterns.

## Support

For issues or questions, check:
1. Backend logs in terminal
2. Browser console for frontend errors
3. Supabase dashboard for database status
4. Groq API dashboard for rate limiting
