from typing import TypedDict

from app.models.es.value_info_es import ValueInfoEs
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant

class ColumnInfoState(TypedDict):
    name: str
    type: str
    role: str
    examples: list
    alias: list
    description: str

class TableInfoState(TypedDict):
    name: str
    role: str
    description: str
    columns: list[ColumnInfoState]

class MetricInfoState(TypedDict):
    name: str
    description: str
    relevant_columns: list
    alias: list

class DateInfoState(TypedDict):
    date: str # 年月日
    weekday: str # 星期
    quarter: str # Q1-Q4

class DBInfoState(TypedDict):
    version: str # 数据库版本
    dialect: str # 方言（数据库名称）

# 通常存储可变数据
class DataAgentState(TypedDict):
    query: str
    keywords: list[str]
    recall_columns: list[ColumnInfoQdrant]
    recall_metrics: list[MetricInfoQdrant]
    recall_values: list[ValueInfoEs]
    table_infos: list[TableInfoState]
    metric_infos: list[MetricInfoState]
    date_info: DateInfoState
    db_info: DBInfoState
    sql: str
    error: str | None
