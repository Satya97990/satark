"""Print the chat models your Adaption key can use (pick one for ADAPTION_MODEL)."""
from common import get_client

client = get_client()
for m in client.models.list().data:
    print(m.id, "-", m.display_name or "")
