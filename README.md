# Contradiction-Aware Legal Reasoning System

An AI-powered legal research platform that detects contradictions between court judgments using retrieval-augmented generation and structured reasoning.

## Features

- **Query Analysis**: Analyze legal queries for contradictions, precedents, comparisons, and evolution
- **Case Database**: Browse and search legal cases with advanced filtering
- **Contradiction Graph**: Interactive visualization of case relationships
- **Agent Logs**: View step-by-step AI reasoning process
- **Legal Assistant**: Chatbot for answering legal questions

## Tech Stack

### Backend
- Python 3.10+
- FastAPI
- ChromaDB (Vector Store)
- Sentence Transformers (Embeddings)
- OpenRouter API (LLM Access)

### Frontend
- React 18 (Vite)
- TailwindCSS
- Framer Motion
- Recharts
- Axios

## Prerequisites

1. Python 3.10 or higher
2. Node.js 18 or higher
3. OpenRouter API key (free key available at https://openrouter.ai/)

## Installation

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt

# Configure OpenRouter API key
# Edit .env file and add your API key:
# OPENROUTER_API_KEY=your_key_here

# Start the backend server
uvicorn api.main --reload
```

The backend will run at http://localhost:8000

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

The frontend will run at http://localhost:5173

## Project Structure

```
backend/
├── api/
│   ├── main.py          # FastAPI app entry point
│   └── routes/
│       ├── query.py     # Query analysis endpoint
│       ├── chat.py      # Chatbot endpoint
│       └── cases.py     # Case management endpoints
├── core/
│   ├── llm.py           # OpenRouter API integration
│   ├── rag_engine.py    # RAG pipeline
│   ├── agents.py        # Multi-agent system
│   └── contradiction_detector.py
├── db/
│   └── chroma_client.py # ChromaDB client
├── data/
│   └── seed_data.py     # Sample legal cases
└── requirements.txt

frontend/
├── src/
│   ├── components/
│   │   ├── Layout.jsx
│   │   ├── Sidebar.jsx
│   │   └── Header.jsx
│   ├── pages/
│   │   ├── Dashboard.jsx
│   │   ├── QueryAnalysis.jsx
│   │   ├── CaseDatabase.jsx
│   │   ├── ContradictionGraph.jsx
│   │   ├── AgentLogs.jsx
│   │   └── LegalChatbot.jsx
│   ├── services/
│   │   └── api.js
│   ├── App.jsx
│   └── main.jsx
└── package.json
```

## API Endpoints

- `POST /api/analyze` - Analyze legal query
- `POST /api/chat` - Chatbot interaction
- `GET /api/cases` - Get case list
- `POST /api/cases` - Add new case
- `GET /api/graph` - Get graph data

## Environment Variables

### Backend (.env)
```
OPENROUTER_API_KEY=your_openrouter_key
LLM_MODEL=meta-llama/llama-3-8b-instruct
TOP_K_RETRIEVAL=10
CHROMA_PERSIST_DIR=./data/chroma
```

## Sample Cases

The system includes 12 sample legal cases covering:
- Indian Supreme Court cases on privacy (Puttaswamy)
- US Supreme Court cases on free speech (Brandenburg, Alvarez)
- UK House of Lords cases on negligence (Donoghue, Anns)
- US Supreme Court cases on fair use (Google v. Oracle)

## Usage

1. Start the backend server
2. Start the frontend development server
3. Open http://localhost:5173 in your browser
4. Navigate through the different pages to explore the system

## License

MIT License
