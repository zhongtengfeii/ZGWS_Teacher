import asyncio

from langchain_huggingface import HuggingFaceEndpointEmbeddings


from app.conf.app_config import EmbeddingConfig, app_config


class EmbedClientManager:
    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self.client: HuggingFaceEndpointEmbeddings | None = None

    def _get_url(self):
        return f"http://{self.config.host}:{self.config.port}"

    def init(self):
        self.client = HuggingFaceEndpointEmbeddings(model=self._get_url())


# 创建embedding客户端管理器
embedding_client_manager: EmbedClientManager = EmbedClientManager(app_config.embedding)

if __name__ == '__main__':
    async def test():
        # 初始化客户端
        embedding_client_manager.init()
        # 获取客户端
        client = embedding_client_manager.client

        # 将文本向量化

        text1 = 'hello world'
        text2 = '你好 世界'

        vector = client.embed_query(text1)
        print(len(vector)) # 1024

        vectors = client.embed_documents([text1, text2])
        print(len(vectors)) # 2

    asyncio.run(test())