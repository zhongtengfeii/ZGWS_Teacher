from typing import TypedDict


class MetricInfoQdrant(TypedDict):
    id: str
    name: str
    description: str
    alias: list
    relevant_columns: list