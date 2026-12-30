import asyncio

from qdrant_client import AsyncQdrantClient, models

from app.conf.app_config import QdrantConfig, app_config


class QdRantClientManager:
    def __init__(self, config: QdrantConfig):
        self.config = config
        self.client: AsyncQdrantClient | None = None

    def _get_url(self):
        return f"http://{self.config.host}:{self.config.port}"

    def init(self):
        self.client = AsyncQdrantClient(self._get_url())

    async def close(self):
        await self.client.close()

# 创建qdrant客户端管理器
qdrant_client_manager: QdRantClientManager = QdRantClientManager(app_config.qdrant)


if __name__ == '__main__':
    async def test():
        # 初始化客户端
        qdrant_client_manager.init()
        # 获取客户端
        client = qdrant_client_manager.client

        if not await client.collection_exists(collection_name='my_collection'):
            # 创建集合
            await client.create_collection(
                collection_name="my_collection",
                vectors_config=models.VectorParams(
                    size=4, # 向量维度
                    distance=models.Distance.COSINE # 向量相似度算法
                ),
            )

        # 添加数据/修改数据
        await client.upsert(
            collection_name="my_collection",
            points=[
                models.PointStruct(
                    id=11, # id 是 int 或 UUID类型
                    payload={
                        "color": "red",
                        "num": 1
                    },
                    vector=[0.9, 0.1, 0.1, 0.5],
                ),
                models.PointStruct(
                    id=22,
                    payload={
                        "color": "blue",
                        "num": 2
                    },
                    vector=[0.9, 0.1, 0.6, 0.5],
                ),
                models.PointStruct(
                    id=33,
                    payload={
                        "color": "green",
                        "num": 1
                    },
                    vector=[0.9, 0.1, 0.6, 0.1],
                ),
                models.PointStruct(
                    id=44,
                    payload={
                        "color": "pink",
                        "num": 1
                    },
                    vector=[0.2, 0.1, 0.6, 0.5],
                ),
                models.PointStruct(
                    id=55,
                    payload={
                        "color": "yellow",
                        "num": 2
                    },
                    vector=[0.5, 0.4, 0.6, 0.5],
                ),
            ],
        )

        # 删除数据
        await client.delete(
            collection_name="my_collection",
            # [要删除点的id]
            points_selector=[22,44]
        )


        # 查询数据
        results = await client.query_points(
            collection_name="my_collection",
            limit=2,
            query=[0.2, -0.1, 0.6, 0.5],
            score_threshold=0.6, # 阈值，低于阈值的结果不返回
            query_filter=models.Filter( # 过滤，只要payload中num=1的数据
                must=[
                    models.FieldCondition(key='num',match=models.MatchValue(value=1))
                ]
            )
        )
        print(results) # points=[ScoredPoint(id=55, version=9, score=0.81658757, payload={'color': 'yellow', 'num': 2}, vector=None, shard_key=None, order_value=None), ScoredPoint(id=33, version=9, score=0.6544592, payload={'color': 'green', 'num': 1}, vector=None, shard_key=None, order_value=None)]

        # 关闭客户端，释放资源
        await qdrant_client_manager.close()

    asyncio.run(test())