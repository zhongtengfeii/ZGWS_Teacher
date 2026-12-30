import asyncio

from app.clients.embedding_client_manager import embedding_client_manager
from app.clients.es_client_manager import es_client_manager
from app.clients.mysql_client_manager import dw_mysql_client_manager, meta_mysql_client_manager
from app.clients.qdrant_client_manager import qdrant_client_manager
from app.conf.meta_config import meta_config
from app.core.log import logger
from app.repositories.es.value_es_repository import ValueEsRepository
from app.repositories.mysql.dw_mysql_repository import DwMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository
from app.services.meta_knowledge_service import MetaKnowledgeService


# 构建元数据的入口
async def start_build():
    logger.info('开始 构建元数据')
    # 调用 meta_knowledge_service.py 里面的 build 方法构建元数据

    try:
        # 初始所有客户端
        es_client_manager.init()
        dw_mysql_client_manager.init()
        meta_mysql_client_manager.init()
        qdrant_client_manager.init()
        embedding_client_manager.init()

        async with (dw_mysql_client_manager.session_factory() as dw_session,
                    meta_mysql_client_manager.session_factory() as meta_session):
            # 创建 MetaKnowledgeService 类的实例对象
            service = MetaKnowledgeService(
                value_es_repo=ValueEsRepository(es_client_manager.client),
                dw_mysql_repo=DwMysqlRepository(dw_session),
                meta_mysql_repo=MetaMysqlRepository(meta_session),
                column_qdrant_repo=ColumnQdrantRepository(qdrant_client_manager.client),
                metric_qdrant_repo=MetricQdrantRepository(qdrant_client_manager.client),
                embedding_client=embedding_client_manager.client
            )

            await service.build(meta_config)
            # 构建成功，提交事务
            await dw_session.commit()
            await meta_session.commit()

        logger.info('结束 构建元数据')

    except Exception as e:
        # 构建失败，回滚事务
        await dw_session.rollback()
        await meta_session.rollback()
        logger.error(f"构建元数据失败：{str(e)}")
        raise e # 方便调试

    finally:
        # 关闭客户端
        await es_client_manager.close()
        await dw_mysql_client_manager.close()
        await meta_mysql_client_manager.close()
        await qdrant_client_manager.close()

if __name__ == '__main__':
    asyncio.run(start_build())