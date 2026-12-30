from qdrant_client import AsyncQdrantClient


class ColumnQdrantRepository:
    def __init__(self, client: AsyncQdrantClient):
        self.client = client

    # 对qdrant中column集合进行增删改查