import asyncio
from _contextvars import ContextVar

# ContextVar 上下文变量
# ContextVar 是一种跟随当前执行上下文的变量
# ContextVar通常用于异步任务之间的数据互相隔离
# 参数1：上下文变量的标识，说明变量的用途
# 参数2：当未给上下文变量设置值时，默认返回的值
_request_id_context_var: ContextVar = ContextVar('request_id',default='None')

# 设置上下文变量的值
def set_req_id(rid: str):
    _request_id_context_var.set(rid)

# 获取上下文变量的值
def get_req_id()->str:
    return  _request_id_context_var.get()

if __name__ == '__main__':
    # 模拟两个异步请求

    async def request1():
        print(f'请求1执行开始，req_id={get_req_id()}') # None
        set_req_id('11')
        print(f'请求1执行结束，req_id={get_req_id()}') # 11

    async def request2():
        print(f'请求2执行开始，req_id={get_req_id()}') # None
        set_req_id('22')
        print(f'请求2执行结束，req_id={get_req_id()}') # 22

    async def test():
        await asyncio.gather(request1(), request2())

    asyncio.run(test())