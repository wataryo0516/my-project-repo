import json
import ollama
from .config import OllamaConfig
from .models import CypherQueryOutput

MAX_RETRIES = 3

SYSTEM_PROMPT = """あなたはNeo4jのCypherクエリ専門家です。
与えられたグラフスキーマと日本語クエリを元に、正確なCypherクエリを生成してください。

ルール:
- スキーマに存在するラベル・リレーションシップ・プロパティのみ使用する
- 読み取りクエリにはMATCH/RETURN、書き込みにはCREATE/MERGE/SETを使う
- クエリは1つのCypher文として出力する
"""


def generate_cypher(
    query: str,
    schema_str: str,
    config: OllamaConfig,
    error_feedback: str | None = None,
) -> tuple[CypherQueryOutput | None, str | None]:
    """CypherクエリをLLMで生成する。成功時は(result, None)、失敗時は(None, error)を返す。"""
    client = ollama.Client(host=config.base_url)
    schema = CypherQueryOutput.model_json_schema()

    user_content = f"{schema_str}\n\n日本語クエリ: {query}"
    if error_feedback:
        user_content += f"\n\n前回のCypherでエラーが発生しました:\n{error_feedback}\n修正してください。"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat(
                model=config.model,
                messages=messages,
                format=schema,
            )
            content = response.message.content
            data = json.loads(content)
            result = CypherQueryOutput.model_validate(data)
            return result, None
        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                return None, str(e)

    return None, "最大リトライ回数に達しました"
