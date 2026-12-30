from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant
from app.prompt.prompt_loader import load_prompt


async def recall_column(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 给前端输出的内容
    runtime.stream_writer({"stage": "召回字段信息"})

    query = state["query"]
    keywords = state["keywords"]
    embedding_client = runtime.context["embedding_client"]
    column_qdrant_repo = runtime.context["column_qdrant_repo"]

    # 1.利用大模型对用户的提问进行语义分词
    # 2.将jieba分词的结果和大模型语义分词去重合并
    # 3.对合并后的关键词进行向量化，然后检索召回

    # 提示词模板
    prompt = PromptTemplate(
        template=load_prompt('extend_keywords_for_column_recall.prompt'),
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
    keywords = list(set(results+keywords))

    # {column_id : ColumnInfoQdrant}
    recall_column_dict: dict[str, ColumnInfoQdrant] = {}

    for keyword in keywords:
        # 将keyword向量化
        vector: list[float] = await embedding_client.aembed_query(keyword)

        # 检索召回
        payloads: list[ColumnInfoQdrant] = await column_qdrant_repo.search(vector)

        # 遍历去重
        for payload in payloads:
            column_id = payload['id']
            if column_id not in recall_column_dict:
                recall_column_dict[column_id] = payload

    # 将字典转成列表
    recall_columns: list[ColumnInfoQdrant] = list(recall_column_dict.values())

    logger.info(f'召回字段信息：{recall_columns}')

    # 更新状态数据
    return {"recall_columns": recall_columns}