import sys
import uuid
from pathlib import Path

from loguru import logger

from app.conf.app_config import app_config
from app.core.context import get_req_id

# 清空默认输出格式
logger.remove()

# 配置日志输出格式
log_format = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "  # 绿色显示日志时间（精确到毫秒）
    "<level>{level: <8}</level> | "  # 按级别颜色显示日志级别（左对齐，占8个字符）
    "<magenta>request_id - {extra[request_id]}</magenta> | "  # 品红色显示request_id（从日志extra中获取）
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "  # 青色显示日志所在文件、函数、行号
    "<level>{message}</level>"  # 按级别颜色显示日志正文
)

# Loguru在每次日志输出之前，都会调用inject_request_id向record["extra"]对象注入请求id
def inject_request_id(record):
    """
    Loguru 日志补丁函数：为日志记录对象注入 request_id（请求唯一标识）
    保证每条日志都能关联到对应的请求，便于问题排查和请求链路追踪

    Args:
        record: Loguru 的日志记录对象，包含日志的所有上下文信息（如时间、级别、extra 等）
    """
    request_id = get_req_id()

    if request_id == 'None':
        request_id = uuid.uuid4()

    # 将 request_id 存入日志记录的 extra 字段，供日志格式中 {extra[request_id]} 调用
    record["extra"]["request_id"] = request_id

# 给日志打补丁
logger = logger.patch(inject_request_id)

if app_config.logging.console.enable:
    # 添加控制日志输出
    logger.add(
        sink=sys.stdout,# 控制台输出日志
        level=app_config.logging.console.level, # 日志输出级别
        format=log_format, # 日志输出格式
    )

# 获取日志文件保存的路径
log_path = Path(__file__).parents[2] / 'logs/app.log'

if app_config.logging.file.enable:
    # 添加文件日志输出
    logger.add(
        sink=log_path, # 日志文件保存的路径
        level=app_config.logging.file.level,
        format=log_format,
        rotation=app_config.logging.file.rotation, # 按照日志文件大小分割文件
        retention=app_config.logging.file.retention, # 日志的有效期，过期自动删除
        encoding='utf-8'
    )

if __name__ == '__main__':
    logger.debug('调试信息')
    logger.info('普通信息')
    logger.warning('警告信息')
    logger.error('错误信息')
    # loguru有默认的输出格式和样式
    # 如果需要自定义输出格式，需要先清空默认样式