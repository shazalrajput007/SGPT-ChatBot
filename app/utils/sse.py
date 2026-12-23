import json


def sse_event(data: dict) -> str:
    """Dict ko SSE format mein badalta hai: 'data: {...}\\n\\n'"""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"