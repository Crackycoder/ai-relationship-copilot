import asyncio
import uuid

import chromadb
from chromadb.api.models.Collection import Collection
from langchain_openai import OpenAIEmbeddings

from app.core.config import settings


class VectorService:
    def __init__(self) -> None:
        self._collection: Collection | None = None
        self._embeddings = OpenAIEmbeddings(model="text-embedding-3-small", api_key=settings.openai_api_key) if settings.openai_api_key else None

    def _get_collection(self) -> Collection:
        if self._collection is None:
            client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
            self._collection = client.get_or_create_collection("relationship_memories", metadata={"hnsw:space": "cosine"})
        return self._collection

    async def _embedding(self, text: str) -> list[float] | None:
        if not self._embeddings:
            return None
        return await self._embeddings.aembed_query(text)

    async def upsert(self, memory_id: uuid.UUID, user_id: uuid.UUID, content: str, category: str) -> None:
        try:
            embedding = await self._embedding(content)
            kwargs = {
                "ids": [str(memory_id)],
                "documents": [content],
                "metadatas": [{"user_id": str(user_id), "category": category}],
            }
            if embedding:
                kwargs["embeddings"] = [embedding]
            await asyncio.to_thread(self._get_collection().upsert, **kwargs)
        except Exception:
            return

    async def search(self, user_id: uuid.UUID, query: str, limit: int = 5) -> list[str]:
        try:
            embedding = await self._embedding(query)
            kwargs = {"n_results": limit, "where": {"user_id": str(user_id)}}
            if embedding:
                kwargs["query_embeddings"] = [embedding]
            else:
                kwargs["query_texts"] = [query]
            result = await asyncio.to_thread(self._get_collection().query, **kwargs)
            return (result.get("documents") or [[]])[0]
        except Exception:
            return []

    async def delete(self, memory_id: uuid.UUID) -> None:
        try:
            await asyncio.to_thread(self._get_collection().delete, ids=[str(memory_id)])
        except Exception:
            return


vector_service = VectorService()
