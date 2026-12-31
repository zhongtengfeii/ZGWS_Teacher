import yaml
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt


async def filter_metric(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "过滤指标信息"})

    query = state["query"]
    metric_infos = state["metric_infos"]

    # 提示词模板
    prompt = PromptTemplate(
        template=load_prompt('filter_metric_info.prompt'),
        input_variables=['query', 'metric_infos'],
    )

    # 输出解析器
    output_parser = JsonOutputParser()

    # 创建处理链
    chain = prompt | llm | output_parser

    # 执行处理链
    results: list[str] = await chain.ainvoke({
        "query": query,
        "metric_infos": yaml.dump(  # 转成yaml字符串
            metric_infos,
            allow_unicode=True,  # 保留中文
            sort_keys=False,  # 不对数据中的key排序
        )
    })
    # results=['指标1', '指标2']
    logger.info(f"llm过滤指标信息：{results}")

    for metric_info in metric_infos[:]:
        if metric_info['name'] not in results:
            metric_infos.remove(metric_info)

    logger.info(f"过滤指标信息：{metric_infos}")

    # 更新状态数据
    return {"metric_infos": metric_infos}