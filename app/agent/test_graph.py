"""
状态图：StateGraph对象
节点：实现特定功能的函数
状态：包含多个可变数据，在图的各个节点之间流传
边：两个节点的连线，也表节点之间的数据流向

节点函数的参数：
    state: 状态对象（通常保存可变的数据）
    runtime: 运行时对象（通常保存不变的数据）
        context: 运行时的上下文信息
        stream_writer: 向调用者输出自定义数据
        store: 长期记忆（跨会话共享数据）
    config: 保存配置信息（thread_id）
"""
import asyncio
from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.runtime import Runtime


class MyState(TypedDict):
    query: str
    error: str
    sql: str

class MyContext(TypedDict):
    dw_mysql_repo: str
    metat_mysql_repo: str


def test_node1(state: MyState, runtime: Runtime[MyContext], config: RunnableConfig):
    print('执行 test_node1 节点')

    query = state['query']
    dw_mysql_repo = runtime.context['dw_mysql_repo']
    # thread_id = config['thread_id']
    print('query=',query)
    print('dw_mysql_repo=',dw_mysql_repo)

    runtime.stream_writer({"data": "自定义输出内容1"})

    # 更新状态数据
    return {"error": "error message"}

def test_node2(state: MyState, runtime: Runtime[MyContext], config: RunnableConfig):
    print('\n执行 test_node2 节点')

    query = state['query']
    dw_mysql_repo = runtime.context['dw_mysql_repo']
    # thread_id = config['thread_id']
    print('query=',query)
    print('dw_mysql_repo=',dw_mysql_repo)

    runtime.stream_writer({"data":"自定义输出内容2"})

    # 更新状态数据
    return {"sql": "select * from dim_custom"}

# 创建图构建器
graph_builder = StateGraph(state_schema=MyState, context_schema=MyContext)

# 添加节点
graph_builder.add_node('node1',test_node1)
graph_builder.add_node('node2',test_node2)

# 添加边
graph_builder.add_edge(START,'node1')
graph_builder.add_edge('node1','node2')
graph_builder.add_edge('node2',END)

# 编译图
graph = graph_builder.compile()
# print(graph) # CompiledStateGraph object

if __name__ == '__main__':
    async def test():
        # 创建state对象
        state = MyState(query='你是谁')

        # 创建context对象
        context = MyContext(
            dw_mysql_repo='dw_mysql_repo',
            metat_mysql_repo='metat_mysql_repo'
        )

        # 执行图
        async for chunk in graph.astream(
            input=state,
            context=context,
            # config={"configurable":{"thread_id": 'thread_123'}},
            stream_mode="custom"
            # updates 流式输出的chunk为当前节点更新的内容
            # values 流式输出的chunk为当前所有的状态数据
            # custom 流式输出的chunk为runtime.stream_writer()输出的内容
        ):
            print('---------------',chunk)

    asyncio.run(test())