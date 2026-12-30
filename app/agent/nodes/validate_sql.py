from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState


def validate_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "校验SQL"})

    # 更新状态数据
    # return {"error": None} # 校验成功
    return {"error": "error messages"} # 校验失败