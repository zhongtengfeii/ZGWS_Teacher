from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.conf.meta_config import MetaConfig, TableConfig, MetricConfig
from app.core.log import logger
from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.mysql.metric_info_mysql import MetricInfoMySQL
from app.models.mysql.table_info_mysql import TableInfoMySQL
from app.repositories.es.value_es_repository import ValueEsRepository
from app.repositories.mysql.dw_mysql_repository import DwMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository


class MetaKnowledgeService:
    def __init__(
            self,
            value_es_repo: ValueEsRepository,
            dw_mysql_repo: DwMysqlRepository,
            meta_mysql_repo: MetaMysqlRepository,
            column_qdrant_repo: ColumnQdrantRepository,
            metric_qdrant_repo: MetricQdrantRepository,
            embedding_client: HuggingFaceEndpointEmbeddings
    ):
        self.value_es_repo = value_es_repo
        self.dw_mysql_repo = dw_mysql_repo
        self.meta_mysql_repo = meta_mysql_repo
        self.column_qdrant_repo = column_qdrant_repo
        self.metric_qdrant_repo = metric_qdrant_repo
        self.embedding_client = embedding_client

    # 构建元数据的业务
    async def build(self, config: MetaConfig):
        logger.info('开始 构建业务')

        # 所有业务：
        # 1.收集表信息存储到table_info
        # 2.收集字段信息存储到column_info
        # 3.收集指标信息存储到metric_info
        # 4.收集字段和指标关联信息存储到column_metric
        # 5.为字段信息建立向量索引
        # 6.为指标信息建立向量索引
        # 7.为指字段取值建立全文索引
        # 需要调用持久层repository中的方法操作数据库

        if config.tables:
            # 处理表相关的信息

            # 1.保存表信息到meta库中的table_info
            column_infos: list[ColumnInfoMySQL] = await self._save_table_infos_to_meta(config.tables)
            logger.info('保存表信息')

            # 2.保存字段信息到meta库中的column_info
            await self._save_column_infos_to_meta(column_infos)
            logger.info('保存字段信息')

            # 3.为字段信息建立向量索引
            await self._save_column_infos_to_qdrant(column_infos)
            logger.info('为字段信息建立向量索引')

            # 4.为字段取值建立全文索引
            await self._save_column_values_to_es(config.tables, column_infos)
            logger.info('为字段取值建立全文索引')


        if config.metrics:
            # 处理指标相关的信息
            # 1.保存指标信息到meta库中的metric_info
            metric_infos: list[MetricInfoMySQL] = await self._save_metric_infos_to_meta(config.metrics)
            logger.info('保存指标信息')

            # 2.为指标信息建立向量索引
            await self._save_metric_infos_to_qdrant(metric_infos)
            logger.info('为指标信息建立向量索引')

            # 3.保存字段和指标关联信息到meta库中的column_metric
            await self._save_column_metric_to_meta(config.metrics)



    async def _save_table_infos_to_meta(self, tables: list[TableConfig]) -> list[ColumnInfoMySQL]:
        # 收集表信息
        table_infos: list[TableInfoMySQL] = []

        # 收集字段信息
        column_infos: list[ColumnInfoMySQL] = []

        for table in tables:
            # 创建ORM对象
            table_info = TableInfoMySQL(
                id=table.name,
                name=table.name,
                description=table.description,
                role=table.role
            )
            table_infos.append(table_info)

            # 查询dw库中当前table中所有字段的数据类型
            # {字段名：字段的数据类型}
            column_types: dict[str, str] = await self.dw_mysql_repo.get_column_types(table.name)

            for column in table.columns:
                # 查询dw库取出当前字段的前8个值
                column_values: list = await self.dw_mysql_repo.get_column_values(table.name, column.name, 8)
                # 创建ORM对象
                column_info = ColumnInfoMySQL(
                    id=f"{table.name}.{column.name}",
                    name=column.name,
                    type=column_types[column.name], # 查询获取
                    role=column.role,
                    examples=column_values, # 查询获取
                    description=column.description,
                    alias=column.alias,
                    table_id=table.name
                )
                column_infos.append(column_info)


        # 保存表信息
        self.meta_mysql_repo.save_table_infos(table_infos)

        # 返回字段信息列表
        return column_infos




    async def _save_column_infos_to_meta(self, column_infos: list[ColumnInfoMySQL]):
        self.meta_mysql_repo.save_column_infos(column_infos)



    async def _save_column_infos_to_qdrant(self, column_infos: list[ColumnInfoMySQL]):
        pass

    async def _save_column_values_to_es(self, tables: list[TableConfig], column_infos: list[ColumnInfoMySQL]):
        pass

    async def _save_metric_infos_to_meta(self, metrics: list[MetricConfig]) -> list[MetricInfoMySQL]:
        pass

    async def _save_metric_infos_to_qdrant(self, metrics: list[MetricInfoMySQL]):
        pass

    async def _save_column_metric_to_meta(self, metrics: list[MetricConfig]):
        pass


