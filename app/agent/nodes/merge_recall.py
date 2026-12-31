from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, TableInfoState, MetricInfoState, ColumnInfoState
from app.core.log import logger
from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.mysql.table_info_mysql import TableInfoMySQL
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant

async def merge_recall(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "合并召回信息"})

    recall_columns = state["recall_columns"]
    recall_metrics = state["recall_metrics"]
    recall_values = state["recall_values"]
    meta_mysql_repo = runtime.context["meta_mysql_repo"]

    # 节点最终输出的数据
    table_infos: list[TableInfoState] = []
    metric_infos: list[MetricInfoState] = []

    # 1.收集完整的字段信息

    # 1.1以 recall_columns 为主
    # 保存到字段（判断/去重） {column_id : ColumnInfoQdrant}
    column_infos_dict: dict[str, ColumnInfoQdrant] = {column_info['id']:column_info for column_info in recall_columns}

    # 1.2补充：召回指标关联的字段信息
    for metric_info in recall_metrics:
        for column_id in metric_info['relevant_columns']:
            # 判断当前column_id是否在column_infos_dict字典中
            if column_id not in column_infos_dict:
                # 查询meta库获取当前column_id字段的完整信息
                column_info_mysql: ColumnInfoMySQL = await meta_mysql_repo.get_column_info_by_id(column_id)
                # 保存查询的字段信息
                column_infos_dict[column_id] = _convert_column_info_mysql_to_qdrant(column_info_mysql)

    # 1.3补充：召回字段取值对应的字段信息（字段的值添加到axamples中）
    for value_info in recall_values:
        column_id = value_info['column_id']
        # 判断当前column_id是否在column_infos_dict字典中
        if column_id not in column_infos_dict:
            # 查询meta库获取当前column_id字段的完整信息
            column_info_mysql: ColumnInfoMySQL = await meta_mysql_repo.get_column_info_by_id(column_id)
            # 保存查询的字段信息
            column_infos_dict[column_id] = _convert_column_info_mysql_to_qdrant(column_info_mysql)

        # 判断当前字段的值不在示例中
        if value_info['value'] not in column_infos_dict[column_id]['examples']:
            column_infos_dict[column_id]['examples'].append(value_info['value'])


    # 1.4对字段信息按表分组
    # {表1：list[ColumnInfoQdrant], 表2：list[ColumnInfoQdrant]}
    table_columns_dict: dict[str, ColumnInfoQdrant] = {}

    # column_infos_dict.values() = list[ColumnInfoQdrant]
    for column_info in column_infos_dict.values():
        table_id = column_info['table_id'] # 表名
        if table_id not in table_columns_dict:
            # 当前表table_id不在字典table_columns_dict中
            table_columns_dict[table_id] = []
        table_columns_dict[table_id].append(column_info)

    # 1.5补充：相关表的主外键字段信息
    for table_id,columns_list in table_columns_dict.items():
        # 查询meta库获取table_id表的主外键字段信息
        pf_column_infos: list[ColumnInfoMySQL] = await meta_mysql_repo.get_column_infos_by_table_id(table_id)

        for pf_column_info in pf_column_infos:
            # 转换类型
            pf_column_info_qdrant = _convert_column_info_mysql_to_qdrant(pf_column_info)
            # 判断当前的字段信息pf_column_info是否在table_columns_dict字典对应的列表中
            # column_infos_dict -》 {column_id: ColumnInfoQdrant}
            # table_columns_dict -》{表1：list[ColumnInfoQdrant], 表2：list[ColumnInfoQdrant]}
            # table_columns_dict 根据 column_infos_dict 的数据创建
            # 所以，pf_column_info_qdrant['id']不在column_infos_dict中，也不在table_columns_dict中
            if pf_column_info_qdrant['id'] not in column_infos_dict:
                table_columns_dict[table_id].append(pf_column_info_qdrant)


        # 查询meta库获取table_id的表信息
        table_info_mysql: TableInfoMySQL = await meta_mysql_repo.get_table_info_by_table_id(table_id)

        columns: list[ColumnInfoState] = [_convert_column_info_qdrant_to_state(column_info) for column_info in columns_list]

        # 创建 TableInfoState 对象
        table_info = TableInfoState(
            name=table_info_mysql.name,
            role=table_info_mysql.role,
            description=table_info_mysql.description,
            columns=columns,
        )
        table_infos.append(table_info)

    logger.info(f"合并表信息：{table_infos}")


    # 合并指标信息（创建 MetricInfoState 对象）
    metric_infos = [_convert_metric_info_qdrant_to_state(metric_info) for metric_info in recall_metrics]
    logger.info(f"合并指标信息：{metric_infos}")


    # 更新状态数据
    return {"table_infos": table_infos, "metric_infos": metric_infos}



def _convert_column_info_mysql_to_qdrant(column_info_mysql: ColumnInfoMySQL)->ColumnInfoQdrant:
    return ColumnInfoQdrant(
        id=column_info_mysql.id,
        name=column_info_mysql.name,
        description=column_info_mysql.description,
        role=column_info_mysql.role,
        type=column_info_mysql.type,
        examples=column_info_mysql.examples,
        alias=column_info_mysql.alias,
        table_id=column_info_mysql.table_id
    )


def _convert_column_info_qdrant_to_state(column_info: ColumnInfoQdrant)->ColumnInfoState:
    return ColumnInfoState(
        name=column_info['name'],
        type=column_info['type'],
        examples=column_info['examples'],
        alias=column_info['alias'],
        description=column_info['description'],
        role=column_info['role'],
    )


def _convert_metric_info_qdrant_to_state(metric_info: MetricInfoQdrant)->MetricInfoState:
    return MetricInfoState(
        name=metric_info['name'],
        description=metric_info['description'],
        relevant_columns=metric_info['relevant_columns'],
        alias=metric_info['alias']
    )
