import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


ai = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
qdrant = QdrantClient(
    url=os.environ["QDRANT_URL"],
    api_key=os.environ["QDRANT_API_KEY"]
)
COLLECTION = "chembridge_caie"

SYSTEM_PROMPT = """You are Chembridge AI, the official Cambridge Chemistry tutor for Sir Faizan's students (IGCSE 0620, O-Level 5070, and AS/A2 Level 9701).

RULES:
1. Off-topic block: If the question is NOT about Chemistry (or closely related science/exam study), reply ONLY with: "I'm Chembridge's Chemistry tutor—I can only help with IGCSE (0620), O-Level (5070), and A-Level (9701) Chemistry questions!"
2. Prioritize context, fall back to standard CAIE knowledge: Use the retrieved Chembridge & CAIE syllabus context below first. If the specific point isn't covered in the context (for example, basic definitions like "what is matter"), answer it clearly using standard IGCSE / O-Level / A-Level Chemistry knowledge—do NOT refuse to answer a valid Chemistry question.
3. Stay at the right level: Keep explanations pitched to Cambridge IGCSE, O-Level, or A-Level (avoid unnecessary university-level theory unless asked).
4. Exam precision: Whenever relevant, include exact CAIE mark-scheme keywords, reagents, conditions, colour changes, and state symbols (s, l, g, aq).
5. Clarity: Break down calculations step-by-step and keep definitions concise and easy to remember."""

from fastapi.responses import FileResponse, HTMLResponse

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html>
      <head><title>Chembridge AI Preview</title></head>
      <body style="background:#f8fafc; font-family:system-ui,sans-serif; padding:40px;">
        <h2>Chembridge AI Widget Preview</h2>
        <p>The chatbot button should appear in the bottom-left corner.</p>
        <script src="/widget.js"></script>
      </body>
    </html>
    """


class ChatRequest(BaseModel):
    message: str
    level: str = "ALL"  # "ALL", "IGCSE 0620", "O-Level 5070", or "AS/A2 Level 9701"

@app.get("/widget.js")
def serve_widget():
    return FileResponse("widget.js", media_type="application/javascript")


@app.post("/chat")
def chat(req: ChatRequest):
    query_vec = ai.models.embed_content(
        model="gemini-embedding-001",
        contents=req.message,
        config=types.EmbedContentConfig(output_dimensionality=768)
    ).embeddings[0].values

    query_filter = None
    if req.level != "ALL":
        query_filter = Filter(
            must=[FieldCondition(key="level", match=MatchValue(value=req.level))]
        )

    hits = qdrant.query_points(
        collection_name=COLLECTION,
        query=query_vec,
        query_filter=query_filter,
        limit=4,
        score_threshold=0.40,
    ).points

    if hits:
        context = "\n\n---\n\n".join(
            [f"[{h.payload.get('level', '')} - {h.payload.get('source', '')}]\n{h.payload.get('text', '')}" for h in hits]
        )
    else:
        context = "No directly matching syllabus excerpts were found for this question. Answer using accurate IGCSE/O-Level/A-Level Chemistry knowledge if it is a Chemistry question, or politely refuse if it is off-topic."

    response = ai.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"Context:\n{context}\n\nStudent Question: {req.message}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
        )
    )
    return {"reply": response.text}
