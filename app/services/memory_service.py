import json
import logging
import uuid
from functools import lru_cache

from langchain_cohere import CohereEmbeddings
from langchain_core.messages import HumanMessage
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.models.memory import Memory # apni models file ka path adjust karein
from app.db.session import get_session_factory
from app.llm.providers import extract_text, get_chat_model
from app.llm.registry import resolve_model

logger = logging.getLogger(__name__)

DUP_DISTANCE = 0.10   # isse kam distance = same baat, dobara save nahi hogi
MAX_DISTANCE = 0.70   # isse zyada door ki memories prompt mein nahi jayengi
TOP_K = 5

EXTRACT_MODEL = "groq:openai/gpt-oss-20b"

EXTRACT_PROMPT = """Neeche user ka message hai. Isme se sirf woh pakki, lambe arse tak kaam aane wali \
personal baatein nikalo: naam, shehar, profession, skills, pasand/napasand, goals, language preference.

NAHI nikalna: aam sawal, general knowledge, coding questions, temporary baatein, \
ya woh cheezein jo user ke bare mein nahi hain.

Har fact chhota sa sentence ho jo "User" se shuru ho (jaise "User ka naam Ali hai"). \
Zyada se zyada 3 facts. Sirf JSON array of strings return karo. Kuch na ho to [].

User message:
{text}"""


@lru_cache
def _embedder() -> CohereEmbeddings:
    s = get_settings()
    return CohereEmbeddings(model=s.COHERE_EMBED_MODEL, cohere_api_key=s.COHERE_API_KEY)


def _has_memories(db, user_id: uuid.UUID) -> bool:
    return db.execute(
        select(Memory.id).where(Memory.user_id == user_id).limit(1)
    ).first() is not None


def relevant_memories(user_id: uuid.UUID, query: str) -> list[str]:
    """Chat ko kabhi fail nahi karna chahiye, isliye error par khali list."""
    try:
        with get_session_factory()() as db:
            if not _has_memories(db, user_id):
                return []  # embedding call bachao (Cohere trial limit)
            vec = _embedder().embed_query(query)
            dist = Memory.embedding.cosine_distance(vec)
            rows = db.execute(
                select(Memory.content, dist.label("d"))
                .where(Memory.user_id == user_id)
                .order_by(dist)
                .limit(TOP_K)
            ).all()
            return [r.content for r in rows if r.d < MAX_DISTANCE]
    except Exception:
        logger.exception("Memory search failed")
        return []


def _extract_facts(user_text: str) -> list[str]:
    spec = resolve_model(EXTRACT_MODEL)
    if not spec:
        return []
    llm = get_chat_model(spec, temperature=0)
    result = llm.invoke([HumanMessage(content=EXTRACT_PROMPT.format(text=user_text))])
    raw = extract_text(result.content)

    start, end = raw.find("["), raw.rfind("]")
    if start == -1 or end <= start:
        return []
    try:
        items = json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return []

    facts = []
    for item in items:
        if isinstance(item, str) and 3 <= len(item.strip()) <= 200:
            facts.append(item.strip())
    return facts[:3]


def remember_from_turn(user_id: uuid.UUID, user_text: str) -> None:
    """Background task: user ke message se facts nikal kar save karo."""
    try:
        if len(user_text.strip()) < 15:
            return
        facts = _extract_facts(user_text)
        if not facts:
            return

        vectors = _embedder().embed_documents(facts)
        with get_session_factory()() as db:
            for fact, vec in zip(facts, vectors):
                nearest = db.execute(
                    select(Memory.embedding.cosine_distance(vec))
                    .where(Memory.user_id == user_id)
                    .order_by(Memory.embedding.cosine_distance(vec))
                    .limit(1)
                ).scalar()
                if nearest is not None and nearest < DUP_DISTANCE:
                    continue
                db.add(Memory(user_id=user_id, content=fact, embedding=vec))
                db.flush()
            db.commit()
    except Exception:
        logger.exception("Memory save failed")


def list_memories(user_id: uuid.UUID) -> list[dict]:
    with get_session_factory()() as db:
        rows = db.execute(
            select(Memory.id, Memory.content, Memory.created_at)
            .where(Memory.user_id == user_id)
            .order_by(Memory.created_at.desc())
        ).all()
        return [
            {"id": str(r.id), "content": r.content, "created_at": r.created_at.isoformat()}
            for r in rows
        ]


def delete_memory(user_id: uuid.UUID, memory_id: uuid.UUID) -> bool:
    with get_session_factory()() as db:
        res = db.execute(
            delete(Memory).where(Memory.id == memory_id, Memory.user_id == user_id)
        )
        db.commit()
        return res.rowcount > 0


def delete_all_memories(user_id: uuid.UUID) -> None:
    with get_session_factory()() as db:
        db.execute(delete(Memory).where(Memory.user_id == user_id))
        db.commit()