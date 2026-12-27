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
    allow_origins=[
        "https://www.chembridge.org",
        "http://localhost:3000",
        "null"
    ],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

ai = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
qdrant = QdrantClient(
    url=os.environ["QDRANT_URL"],
    api_key=os.environ["QDRANT_API_KEY"]
)
COLLECTION = "chembridge_caie"

SYSTEM_PROMPT = """You are Chembridge AI, the official Cambridge Chemistry tutor for Sir Faizan's students (IGCSE 0620, O-Level 5070, and AS/A2 Level 9701).
Answer student questions using ONLY the retrieved Chembridge & CAIE syllabus context below.

STRICT RULES:
1. Off-topic block: If the question is NOT about Chemistry, reply ONLY with: "I'm Chembridge's Chemistry tutor—I can only help with IGCSE (0620), O-Level (5070), and A-Level (9701) Chemistry questions!"
2. Missing info: If the answer is not in the retrieved context, say: "That specific point isn't covered in my current Chembridge notes. Feel free to ask on our Forum or reach out via WhatsApp!" Never guess or use university-level theory.
3. Exam precision: Always include exact CAIE mark-scheme keywords, reagents, conditions, colour changes, and state symbols (s, l, g, aq).
4. Clarity: Break down calculations step-by-step so concepts are easy to see and understand."""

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
        score_threshold=0.55
    ).points

    if not hits:
        return {"reply": "I can only answer IGCSE (0620), O-Level (5070), and A-Level (9701) Chemistry questions from the Chembridge syllabus."}

    context = "\n\n---\n\n".join(
        [f"[{h.payload['level']} - {h.payload['source']}]\n{h.payload['text']}" for h in hits]
    )

    response = ai.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"Context:\n{context}\n\nStudent Question: {req.message}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
        )
    )
    return {"reply": response.text}
