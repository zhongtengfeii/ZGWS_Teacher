from datetime import datetime

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, DateInfoState, DBInfoState
from app.core.log import logger


async def add_context(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "添加额外信息"})
    dw_mysql_repo = runtime.context["dw_mysql_repo"]

    today = datetime.today()
    # print(today) # 2026-12-31 14:30:22.887879

    date = today.strftime("%Y%m%d")
    weekday = today.strftime("%A")
    quarter = f"Q{(today.month+2)//3}" # Q1-Q4

    # 创建DateInfoState对象
    date_info = DateInfoState(
        date=date,
        weekday=weekday,
        quarter=quarter
    )

    # 获取数据库方言和版本
    db_info_dict: dict = await dw_mysql_repo.get_db_info()

    # 创建 DBInfoState 对象
    db_info = DBInfoState(**db_info_dict)

    logger.info(f"添加额外信息：{date_info},{db_info}")

    # 更新状态数据
    return {"date_info": date_info, "db_info": db_info}