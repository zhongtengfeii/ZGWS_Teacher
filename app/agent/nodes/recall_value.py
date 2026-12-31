from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.models.es.value_info_es import ValueInfoEs
from app.prompt.prompt_loader import load_prompt


async def recall_value(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "召回字段取值"})

    query = state["query"]
    keywords = state["keywords"]
    value_es_repo = runtime.context["value_es_repo"]

    # 1.利用大模型对用户的提问进行语义分词
    # 2.将jieba分词的结果和大模型语义分词去重合并
    # 3.对合并后的关键词进行向量化，然后检索召回

    # 提示词模板
    prompt = PromptTemplate(
        template=load_prompt('extend_keywords_for_value_recall.prompt'),
        input_variables=['query']
    )

    # 输出解析器
    output_parser = JsonOutputParser()

    # 创建处理链
    chain = prompt | llm | output_parser

    # 执行处理链
    results: list[str] = await chain.ainvoke({"query": query})
    # print(results) # ['销售区域', '销售日期', '商品名称', '销售数量']

    # 合并关键词
    keywords = list(set(results + keywords))

    # {value_id : ValueInfoEs}
    recall_value_dict: dict[str, ValueInfoEs] = {}

    for keyword in keywords:
        # 检索召回
        values: list[ValueInfoEs] = await value_es_repo.search(keyword)

        # 遍历去重
        for value in values:
            value_id = value['id']
            if value_id not in recall_value_dict:
                recall_value_dict[value_id] = value

    # 将字典转成列表
    recall_values: list[ValueInfoEs] = list(recall_value_dict.values())

    logger.info(f'召回字段取值：{recall_values}')

    # 更新状态数据
    return {"recall_values": recall_values}