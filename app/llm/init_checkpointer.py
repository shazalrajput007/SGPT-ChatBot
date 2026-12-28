from langgraph.checkpoint.postgres import PostgresSaver

from app.llm.graph import checkpoint_url

with PostgresSaver.from_conn_string(checkpoint_url()) as saver:
    saver.setup()

print("Checkpoint tables ready")