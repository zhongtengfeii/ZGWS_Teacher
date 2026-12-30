import uuid

from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.conf.meta_config import MetaConfig, TableConfig, MetricConfig
from app.core.log import logger
from app.models.es.value_info_es import ValueInfoEs
from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.mysql.column_metric_mysql import ColumnMetricMySQL
from app.models.mysql.metric_info_mysql import MetricInfoMySQL
from app.models.mysql.table_info_mysql import TableInfoMySQL
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant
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
        # 遍历column_infos列表，对每一个column_info中的name字段、description字段以及alias中的每一个值进行向量化
        # 每一个point包含 id vector  payload
        # point = {
        #     id: uuid.uuid4(),
        #     payload: {column_info},
        #     vector: 对name字段向量化（效率低）
        # }

        # 收集所有point的信息
        points: list[dict] = []

        for column in column_infos:
            payload = ColumnInfoQdrant(
                id=column.id,
                name=column.name,
                description=column.description,
                role=column.role,
                examples=column.examples,
                alias=column.alias,
                table_id=column.table_id,
                type=column.type
            )
            # 处理name字段
            points.append({
                "id": uuid.uuid4(),
                "text": column.name,  # 需要向量化的文本
                "payload": payload
            })

            # 处理description字段
            points.append({
                "id": uuid.uuid4(),
                "text": column.description,  # 需要向量化的文本
                "payload": payload
            })

            # 处理alias字段
            for alia in column.alias:
                points.append({
                    "id": uuid.uuid4(),
                    "text": alia,  # 需要向量化的文本
                    "payload": payload
                })

        # 获取所有需要向量化的文本
        texts = [point['text'] for point in points]
        # vectors = client.embed_documents(texts) 不能一次向量化所有文本

        # 没批向量化的数量
        batch_size = 10

        # 收集所有向量
        vectors: list[list[float]] = []

        for i in range(0, len(texts), batch_size):
            # i - 0
            # i - 10
            # i - 20
            # ...
            # 获取一批向量文本
            batch_texts = texts[i:i + batch_size]

            # 向量化一批文本
            batch_vectors = await self.embedding_client.aembed_documents(batch_texts)

            # vectors.append(batch_vectors) 三维列表
            vectors.extend(batch_vectors)  # 二维列表

        # 获取所有的id
        ids: list[str] = [point['id'] for point in points]

        # 获取所有的payload
        payloads: list[ColumnInfoQdrant] = [point['payload'] for point in points]

        # 保存字段信息到qdrant
        await self.column_qdrant_repo.upsert_column_vectors(ids, vectors, payloads)

    async def _save_column_values_to_es(self, tables: list[TableConfig], column_infos: list[ColumnInfoMySQL]):
        # 遍历配置中的tables表信息，判断字段是否建立全文索引
        # 查询dw库取出需要建立全文索引的字段的所有值
        # 为每一个字段的值创建对应的文档信息（ValueInfoEs对象）

        # 收集配置中所有字段的sync
        # {column_id : sync[bool]}
        column_sync_dict: dict[str, bool] = {}

        value_infos: list[ValueInfoEs] = []

        for table in tables:
            for column in table.columns:
                column_sync_dict[f"{table.name}.{column.name}"] = column.sync

        for column_info in column_infos:
            # 判断字段是否需要建立全文索引
            if column_sync_dict.get(column_info.id, False):
                # 查询dw库取出需要建立全文索引的字段的所有值
                values: list = await self.dw_mysql_repo.get_column_values(column_info.table_id, column_info.name,
                                                                          10000000)

                for value in values:
                    # 为每一个字段的值创建对应的文档信息（ValueInfoEs对象）
                    value_info = ValueInfoEs(
                        id=f"{column_info.id}.{value}",
                        value=value,
                        column_name=column_info.name,
                        table_name=column_info.table_id,
                        type=column_info.type,
                        column_id=column_info.id,
                        table_id=column_info.table_id
                    )
                    value_infos.append(value_info)

        # 保存字段取值信息
        await self.value_es_repo.insert_values(value_infos)

    async def _save_metric_infos_to_meta(self, metrics: list[MetricConfig]) -> list[MetricInfoMySQL]:
        # 收集指标信息
        metric_infos: list[MetricInfoMySQL] = []

        for metric in metrics:
            # 创建MetricInfoMySQL对象
            metric_info = MetricInfoMySQL(
                id=metric.name,
                name=metric.name,
                description=metric.description,
                relevant_columns=metric.relevant_columns,
                alias=metric.alias
            )
            metric_infos.append(metric_info)

        # 保存指标信息
        self.meta_mysql_repo.save_metric_infos(metric_infos)

        return metric_infos

    async def _save_metric_infos_to_qdrant(self, metrics: list[MetricInfoMySQL]):
        # 遍历metrics列表，对每一个metric中的name字段、description字段以及alias中的每一个值进行向量化
        # 每一个point包含 id vector  payload
        # point = {
        #     id: uuid.uuid4(),
        #     payload: {column_info},
        #     vector: 对name字段向量化（效率低）
        # }

        # 收集所有point的信息
        points: list[dict] = []

        for metric in metrics:
            payload = MetricInfoQdrant(
                id=metric.id,
                name=metric.name,
                description=metric.description,
                alias=metric.alias,
                relevant_columns=metric.relevant_columns
            )
            # 处理name字段
            points.append({
                "id": uuid.uuid4(),
                "text": metric.name,  # 需要向量化的文本
                "payload": payload
            })

            # 处理description字段
            points.append({
                "id": uuid.uuid4(),
                "text": metric.description,  # 需要向量化的文本
                "payload": payload
            })

            # 处理alias字段
            for alia in metric.alias:
                points.append({
                    "id": uuid.uuid4(),
                    "text": alia,  # 需要向量化的文本
                    "payload": payload
                })

        # 获取所有需要向量化的文本
        texts = [point['text'] for point in points]
        # vectors = client.embed_documents(texts) 不能一次向量化所有文本

        # 没批向量化的数量
        batch_size = 10

        # 收集所有向量
        vectors: list[list[float]] = []

        for i in range(0, len(texts), batch_size):
            # i - 0
            # i - 10
            # i - 20
            # ...
            # 获取一批向量文本
            batch_texts = texts[i:i + batch_size]

            # 向量化一批文本
            batch_vectors = await self.embedding_client.aembed_documents(batch_texts)

            # vectors.append(batch_vectors) 三维列表
            vectors.extend(batch_vectors)  # 二维列表

        # 获取所有的id
        ids: list[str] = [point['id'] for point in points]

        # 获取所有的payload
        payloads: list[MetricInfoQdrant] = [point['payload'] for point in points]

        # 保存字段信息到qdrant
        await self.metric_qdrant_repo.upsert_metric_vectors(ids, vectors, payloads)

    async def _save_column_metric_to_meta(self, metrics: list[MetricConfig]):
        # 收集字段和指标关联信息
        column_metrics: list[ColumnMetricMySQL] = []

        for metric in metrics:
            for column_id in metric.relevant_columns:
                # 创建ColumnMetricMySQL对象
                column_metric = ColumnMetricMySQL(
                    column_id=column_id,
                    metric_id=metric.name
                )
                column_metrics.append(column_metric)

        # 保存字段和指标关联信息
        self.meta_mysql_repo.save_column_metrics(column_metrics)


