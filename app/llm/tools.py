from langchain_core.tools import tool
from tavily import TavilyClient

from app.core.config import get_settings


@tool
def web_search(query: str) -> str:
    """Internet par latest information search karo. Current events, news, prices,
    weather ya aisi cheezon ke liye use karo jo training data mein na hon."""
    try:
        client = TavilyClient(api_key=get_settings().TAVILY_API_KEY)
        res = client.search(query=query, max_results=5)
    except Exception as exc:
        return f"Search fail ho gayi: {exc}"

    items = res.get("results", [])
    if not items:
        return "Koi result nahi mila."
    return "\n\n".join(
        f"[{i}] {r['title']}\nURL: {r['url']}\n{r['content']}"
        for i, r in enumerate(items, 1)
    )