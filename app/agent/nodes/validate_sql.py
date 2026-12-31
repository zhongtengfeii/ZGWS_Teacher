from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger


async def validate_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "校验SQL"})

    try:
        sql = state['sql']
        dw_mysql_repo = runtime.context['dw_mysql_repo']

        await dw_mysql_repo.to_validate_sql(sql)

        logger.info(f"校验成功")

        return {"error": None}  # 校验成功

    except Exception as e:
        logger.error(f"校验失败：{str(e)}")

        return {"error": f"语法错误：{str(e)}"} # 校验失败