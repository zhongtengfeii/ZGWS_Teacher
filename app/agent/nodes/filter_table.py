import yaml
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt


async def filter_table(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "过滤表信息"})

    query = state["query"]
    table_infos = state["table_infos"]

    # 利用大模型过滤候选的表和字段
    # {
    #     "表名1": ["字段1", "字段2", "..."],
    #     "表名2": ["字段1", "字段2", "..."]
    # }

    # 提示词模板
    prompt = PromptTemplate(
        template=load_prompt('filter_table_info.prompt'),
        input_variables=['query', 'table_infos'],
    )

    # 输出解析器
    output_parser = JsonOutputParser()

    # 创建处理链
    chain = prompt | llm | output_parser

    # 执行处理链
    results: dict[str, str] = await chain.ainvoke({
        "query": query,
        # "table_infos": table_infos, #转成json交给大模型
        "table_infos": yaml.dump( # 转成yaml字符串
            table_infos,
            allow_unicode=True, # 保留中文
            sort_keys=False, # 不对数据中的key排序
        )
    })
    # results={'dim_region': ['region_id', 'region_name'], 'fact_order': ['region_id', 'date_id', 'product_id', 'order_quantity'],
    #  'dim_date': ['date_id'], 'dim_product': ['product_id', 'product_name']}
    logger.info(f"llm过滤表信息：{results}")

    # list1 = table_infos[:]
    for table_info in table_infos[:]:
        # 将不在results中的表名从table_infos中删除
        if table_info['name'] not in results:
            table_infos.remove(table_info) # 删除表信息
        else:
            # 当前表名在results中，则过滤对应的字段
            columns = table_info['columns']
            for column in columns[:]:
                if column['name'] not in results[table_info['name']]:
                    columns.remove(column) # 删除字段信息

    logger.info(f"过滤表信息：{table_infos}")

    # 更新状态数据
    return {"table_infos": table_infos}