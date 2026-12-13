import httpx
from fastapi import HTTPException
from sqlmodel import Session
from .models import Node

def call_node(session: Session, node_id: int, path: str, payload=None, method="POST"):
    node = session.get(Node, node_id)
    if not node or not node.enabled:
        raise HTTPException(400, "Node unavailable")
    url = f"http://{node.address}:{node.agent_port}{path}"
    try:
        r = httpx.request(method, url, json=payload or {}, headers={"Authorization": f"Bearer {node.token}"}, timeout=180)
        r.raise_for_status()
        return r.json()
    except AttributeError:
        raise HTTPException(500, "Node token must be supplied at provisioning time; see setup notes")
    except Exception as e:
        raise HTTPException(502, f"Node operation failed: {str(e)[:180]}")
