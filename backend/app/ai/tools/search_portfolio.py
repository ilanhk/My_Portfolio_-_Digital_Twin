import asyncio
from pathlib import Path

import chromadb
from pydantic import BaseModel, ConfigDict, Field

KB_DIR = Path(__file__).resolve().parent.parent / "kb"
MAX_RESULTS = 3
MAX_COSINE_DISTANCE = 0.70

_collection = None


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(KB_DIR))
        _collection = client.get_collection("twin")
    return _collection


class SearchPortfolioInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    query: str = Field(min_length=1, max_length=300)


def _search(query: str, n_results: int = MAX_RESULTS) -> dict:
    collection = _get_collection()
    collection_size = collection.count()
    if collection_size == 0:
        return {
            "results": [],
            "no_relevant_results": True,
            "message": "No relevant results found.",
            "top_distance": None,
        }

    results = collection.query(
        query_texts=[query],
        n_results=min(n_results, collection_size),
        include=["documents", "metadatas", "distances"],
    )
    documents = (results.get("documents") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]
    top_distance = distances[0] if distances else None
    if top_distance is None or top_distance > MAX_COSINE_DISTANCE:
        return {
            "results": [],
            "no_relevant_results": True,
            "message": "No relevant results found.",
            "top_distance": top_distance,
        }

    relevant_results = [
        {
            "source": meta["source"],
            "type": meta["type"],
            "title": meta["title"],
            "content": doc,
            "distance": distance,
        }
        for doc, meta, distance in zip(documents, metadatas, distances)
        if distance <= MAX_COSINE_DISTANCE
    ]
    return {
        "results": relevant_results,
        "no_relevant_results": not relevant_results,
        **(
            {"message": "No relevant results found."}
            if not relevant_results
            else {}
        ),
        "top_distance": top_distance,
    }


async def search_portfolio(request: SearchPortfolioInput) -> dict:
    # Chroma is synchronous, so keep it off the event loop
    return await asyncio.to_thread(_search, request.query)


SEARCH_PORTFOLIO_TOOL = {
    "type": "function",
    "function": {
        "name": "search_portfolio",
        "description": (
            "Search the owner's project write-ups, career stories, role "
            "descriptions and FAQs. Use it before answering questions about "
            "their experience, projects, or past work. Each result includes "
            "a cosine distance; lower is more relevant. If no_relevant_results "
            "is true, or the results don't support the requested fact, do not "
            "answer from memory: record the question and say you don't know."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What to look for, in natural language.",
                    "minLength": 1,
                    "maxLength": 300,
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}