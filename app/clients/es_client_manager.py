import asyncio

from elasticsearch import AsyncElasticsearch

from app.conf.app_config import ESConfig, app_config


class EsClientManager:
    def __init__(self, config: ESConfig):
        self.config = config
        self.client: AsyncElasticsearch | None = None

    def _get_url(self):
        return f"http://{self.config.host}:{self.config.port}"

    def init(self):
        self.client = AsyncElasticsearch(self._get_url())

    async def close(self):
        await self.client.close()

# 创建es客户端管理器
es_client_manager: EsClientManager = EsClientManager(app_config.es)

if __name__ == '__main__':
    async def test():
        # 初始化客户端
        es_client_manager.init()
        # 获取客户端
        client = es_client_manager.client

        if not await client.indices.exists(index='test_index'):
            # 创建索引并定义mappings
            await client.indices.create(
                index="test_index",
                mappings={
                    "dynamic": False,# 关闭动态mapping
                    "properties": {
                        "name": {
                            "type": "text"
                        },
                        "author": {
                            "type": "text"
                        },
                        "release_date": {
                            "type": "date",
                            "format": "yyyy-MM-dd"
                        },
                        "page_count": {
                            "type": "integer"
                        }
                    }
                },
            )

        # 添加单条文档
        await client.index(
            index="test_index",
            document={
                "name": "Snow Crash",
                "author": "Neal Stephenson",
                "release_date": "1992-06-01",
                "page_count": 470
            },
        )

        # 添加多条文档
        await client.bulk(
            operations=[
                {
                    "index": {
                        "_index": "test_index"
                    }
                },
                { # 文档
                    "name": "Revelation Space",
                    "author": "Alastair Reynolds",
                    "release_date": "2000-03-15",
                    "page_count": 585
                },
                {
                    "index": {
                        "_index": "test_index"
                    }
                },
                {
                    "name": "1984",
                    "author": "George Orwell",
                    "release_date": "1985-06-01",
                    "page_count": 328
                },
                {
                    "index": {
                        "_index": "test_index"
                    }
                },
                {
                    "name": "Fahrenheit 451",
                    "author": "Ray Bradbury",
                    "release_date": "1953-10-15",
                    "page_count": 227
                },
                {
                    "index": {
                        "_index": "test_index"
                    }
                },
                {
                    "name": "Brave New World",
                    "author": "Aldous Huxley",
                    "release_date": "1932-06-01",
                    "page_count": 268
                },
                {
                    "index": {
                        "_index": "test_index"
                    }
                },
                {
                    "name": "The Handmaids Tale",
                    "author": "Margaret Atwood",
                    "release_date": "1985-06-01",
                    "page_count": 311
                }
            ],
            # refresh=True # 自动刷新保存数据，ES默认1秒刷新数据
        )

        # 查询所有文档
        # results = await client.search(
        #     index="test_index",
        # )
        # print(results['hits']['hits'])

        # 分词查询
        resp = await client.search(
            index="test_index",
            query={
                "match": {
                    "name": "brave"
                }
            },
        )
        print(resp['hits']['hits'][0]['_source'])


        await es_client_manager.close()

    asyncio.run(test())