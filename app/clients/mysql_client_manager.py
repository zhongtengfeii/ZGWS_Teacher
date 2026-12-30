import asyncio

from sqlalchemy import text, Select
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine, AsyncSession, async_sessionmaker

from app.conf.app_config import DBConfig, app_config
from app.models.mysql.table_info_mysql import TableInfoMySQL


class MySQLClientManager:
    def __init__(self, config: DBConfig):
        self.config = config
        self.engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker | None = None

    # 获取连接url
    def _get_url(self):
        return f"mysql+asyncmy://{self.config.user}:{self.config.password}@{self.config.host}/{self.config.database}?charset=utf8mb4"

    # 初始化客户端
    def init(self):
        # 创建异步引擎
        self.engine = create_async_engine(
            self._get_url(),
            pool_size=10, # 初始创建的常驻连接数
            pool_pre_ping=True, # 每次从连接池获取连接时，会执行一个ping命令，如果连接不可用，会从连接池中移除并自动创建一个新连接
        )

        # 创建异步会话工厂函数
        self.session_factory = async_sessionmaker(
            self.engine,
            autoflush=True, # 自动刷新，自动将未提交事务的更新同步到数据暂存区，可以查询到最新数据
            autobegin=True, # 首次数据库操作会自动开启事务
            expire_on_commit=False, # 提交事务后，ORM对象中的属性不过期
        )

    # 关闭客户端
    async def close(self):
        await self.engine.dispose()

# 创建操作dw库的客户端管理器
dw_mysql_client_manager: MySQLClientManager = MySQLClientManager(app_config.db_dw)

# 创建操作meta库的客户端管理器
meta_mysql_client_manager: MySQLClientManager = MySQLClientManager(app_config.db_meta)

if __name__ == '__main__':
    async def test():
        # 初始化客户端
        dw_mysql_client_manager.init()

        # async with AsyncSession(dw_mysql_client_manager.engine) as session:

        async with dw_mysql_client_manager.session_factory() as session:
            # 执行sql语句
            sql = 'select * from dim_customer limit 3'
            result = await session.execute(text(sql))
            # print(result) # CursorResult object

            # 获取所有数据（元组列表）
            # print(result.all()) # [('C001', '李伟', '男', '黄金'), ('C002', '王芳', '女', '白银'), ('C003', '张敏', '女', '黄金')]

            # 获取所有数据（字典列表）
            # print(result.mappings().all()) # [{},{},{}]

            # 获取第一行第一列
            # print(result.scalar()) # C001

            # 每一行的第一列
            print(result.scalars().all()) # ['C001', 'C002', 'C003']

        # 关闭客户端，释放资源
        await dw_mysql_client_manager.close()

    # asyncio.run(test())


    async def test_orm():
        # 初始化客户端
        meta_mysql_client_manager.init()

        # async with AsyncSession(dw_mysql_client_manager.engine) as session:

        async with meta_mysql_client_manager.session_factory() as session:
            # 创建ORM对象
            table1 = TableInfoMySQL(
                id='111',
                name='test1',
                role='dim',
                description='测试test1。。。',
            )
            table2 = TableInfoMySQL(
                id='222',
                name='test2',
                role='dim',
                description='测试test2。。。',
            )

            # 添加数据
            session.add_all([table1, table2])
            # session.add(table1)
            # session.add(table2)



            # 查询数据
            result: TableInfoMySQL = await session.get(TableInfoMySQL,'111')
            # print(result.name) # test1

            # 修改数据
            result.name = 'test1234'
            # table2.name = 'test5678' # 此时table2和数据库中的数据没有映射关系，不能修改数据

            # 查询多条数据
            results = await session.execute(
                Select(TableInfoMySQL)
                .limit(3)
            )
            # print(results) # 迭代器对象
            # print(results.all()) # [orm对象, orm对象...]

            # rows = results.all()
            # print(rows[0][0].name) # test1234

            # print(results.scalars().all()[0].name)

            # 删除数据
            # await session.delete(result)

            # 提交事务
            await session.commit()


        # 关闭客户端，释放资源
        await meta_mysql_client_manager.close()

    asyncio.run(test_orm())


