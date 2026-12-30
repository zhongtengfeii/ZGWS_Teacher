from dataclasses import dataclass
from pathlib import Path

import yaml
from omegaconf import OmegaConf

# 获取yaml文件的路径
# yaml_path = Path(__file__).parents[2] / 'conf/test_config.yaml'

# 获取yaml文件内容
# with open(yaml_path,'r',encoding='utf-8') as f:
#     yaml_data = yaml.safe_load(f)
#     print(yaml_data) # {'name': '张三', 'age': 23, 'gender': '男', 'friends': ['李四', '王五']}
#     print(yaml_data['name']) # 张三


# 使用OmegaConf插件加载yaml配置文件

# 获取yaml文件的路径
yaml_path = Path(__file__).parents[2] / 'conf/test_config.yaml'

# 获取yaml文件内容
yaml_data = OmegaConf.load(yaml_path)
# print(yaml_data) # {'name': '张三', 'age': 23, 'gender': '男', 'friends': ['李四', '王五']}

# 定义数据类
@dataclass
class TestConfig:
    name: str
    age: int
    gender: str
    friends: list[str]

yaml_data: TestConfig = OmegaConf.to_object(OmegaConf.merge(TestConfig, yaml_data))
print(yaml_data) # TestConfig(name='张三', age=23, gender='男', friends=['李四', '王五'])
print(yaml_data.name) # 张三