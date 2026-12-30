from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState


async def recall_column(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "召回字段信息"})

    # 更新状态数据
    return {}