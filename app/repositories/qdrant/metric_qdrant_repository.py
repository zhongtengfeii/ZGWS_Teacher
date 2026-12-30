from qdrant_client import AsyncQdrantClient


class MetricQdrantRepository:
    def __init__(self, client: AsyncQdrantClient):
        self.client = client

    # 对qdrant中metric集合进行增删改查