from pathlib import Path


def load_prompt(name: str)->str:
    # 获取文件路径
    prompt_path = Path(__file__).parents[2] / f'prompts/{name}'

    return prompt_path.read_text(encoding='utf-8')

if __name__ == '__main__':
    print(load_prompt('generate_sql.prompt'))