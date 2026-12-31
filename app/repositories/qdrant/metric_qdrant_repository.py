from qdrant_client import AsyncQdrantClient, models

from app.conf.app_config import app_config
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant


class MetricQdrantRepository:
    collection_name = 'metric_qdrant'
    client: AsyncQdrantClient
    def __init__(self, client: AsyncQdrantClient):
        self.client = client

    # 对qdrant中metric集合进行增删改查
    async def upsert_metric_vectors(self, ids: list[str], vectors: list[list[float]],
                                    payloads: list[MetricInfoQdrant]):
        # 判断集合是否存在
        if not await self.client.collection_exists(self.collection_name):
            # 异步创建集合
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=app_config.qdrant.embedding_size,  # 向量维度
                    distance=models.Distance.COSINE  # 向量相似度算法
                ),
            )

        # 添加数据/修改数据
        # await self.client.upsert(
        #     collection_name="my_collection",
        #     points=[
        #         models.PointStruct(
        #             id=ids[i],  # id 是 int 或 UUID类型
        #             payload=payloads[i],
        #             vector=vectors[i]
        #         )
        #         for i in range(len(ids))
        #     ],
        # )

        batch_size = 10
        for i in range(0, len(ids), batch_size):
            # 获取分批数据
            batch_ids = ids[i:i + batch_size]
            batch_vectors = vectors[i:i + batch_size]
            batch_payloads = payloads[i:i + batch_size]

            # 分批添加数据
            await self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    models.PointStruct(
                        id=batch_ids[n],  # id 是 int 或 UUID类型
                        payload=batch_payloads[n],
                        vector=batch_vectors[n]
                    )
                    for n in range(len(batch_ids))
                ],
            )

    async def search(self, vector: list[float]) -> list[MetricInfoQdrant]:
        # 查询数据
        results = await self.client.query_points(
            collection_name=self.collection_name,
            query=vector,
            score_threshold=0.6  # 阈值，低于阈值的结果不返回
        )
        # return [point.payload for point in results.points] # [{},{},{}]
        return [MetricInfoQdrant(**point.payload) for point in results.points]