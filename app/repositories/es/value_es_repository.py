from elasticsearch import AsyncElasticsearch


class ValueEsRepository:
    def __init__(self, client: AsyncElasticsearch):
        self.client = client

    # 对ES中value索引进行增删改查