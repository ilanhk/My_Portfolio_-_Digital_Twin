import asyncio
from pathlib import Path

import chromadb
from pydantic import BaseModel, ConfigDict, Field

KB_DIR = Path(__file__).resolve().parent.parent / "kb"
MAX_RESULTS = 3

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


def _search(query: str) -> dict:
    results = _get_collection().query(
        query_texts=[query],
        n_results=MAX_RESULTS,
    )
    return {
        "results": [
            {
                "source": meta["source"],
                "type": meta["type"],
                "title": meta["title"],
                "content": doc,
            }
            for doc, meta in zip(results["documents"][0], results["metadatas"][0])
        ]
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
            "their experience, projects, or past work. If the results don't "
            "answer the question, say you don't know."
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