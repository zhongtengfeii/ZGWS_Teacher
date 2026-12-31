from elasticsearch import AsyncElasticsearch

from app.models.es.value_info_es import ValueInfoEs


class ValueEsRepository:
    index_name = 'value_index'
    def __init__(self, client: AsyncElasticsearch):
        self.client = client

    # 对ES中value索引进行增删改查
    async def insert_values(self, value_infos: list[ValueInfoEs]):
        if not await self.client.indices.exists(index=self.index_name):
            # 创建索引并定义mappings
            await self.client.indices.create(
                index=self.index_name,
                mappings={
                    "dynamic": False,# 关闭动态mapping
                    "properties": {
                        "id": {"type": "keyword"},
                        "value": {
                            "type": "text",
                            "analyzer": "ik_max_word", # 建立索引分词器
                            "search_analyzer": "ik_max_word", # 检索使用的分词器
                        },
                        "type": {"type": "keyword"},
                        "column_name": {"type": "keyword"},
                        "column_id": {"type": "keyword"},
                        "table_id": {"type": "keyword"},
                        "table_name": {"type": "keyword"},
                    }
                },
            )

            # 添加多条文档
            # await self.client.bulk(
            #     operations=[ # 1条文档 = item1 + item2
            #         { # item1
            #             "index": {
            #                 "_index": "test_index"
            #             }
            #         },
            #         {  # item2
            #             "name": "Revelation Space",
            #             "author": "Alastair Reynolds",
            #             "release_date": "2000-03-15",
            #             "page_count": 585
            #         }
            #     ]
            # )

            # 收集所有要添加的文档
            operations = []

            item1 = {
                        "index": {
                            "_index": self.index_name
                        }
                    }

            for item2 in value_infos:
                operations.append(item1)
                operations.append(item2)

            # 分批添加数据
            batch_size = 20
            for i in range(0, len(operations), batch_size):
                batch_operations = operations[i:i + batch_size]
                await self.client.bulk(
                    operations=batch_operations
                )

    async def search(self, keyword: str) -> list[ValueInfoEs]:
        # 查询数据
        results = await self.client.search(
            index=self.index_name,
            query={
                "match": { # 分词匹配
                    "value": keyword
                }
            },
            size=5,
            min_score=0.6
        )
        return [ValueInfoEs(**item['_source']) for item in results["hits"]["hits"]]