import json
import ollama
from .config import OllamaConfig
from .models import QueryComplexityResult

MAX_RETRIES = 3

SYSTEM_PROMPT = """あなたはグラフデータベースの専門家です。
ユーザーの日本語クエリを分析し、Cypherクエリ生成に適した形に整理してください。

クエリが複雑な場合（複数の条件、曖昧な表現、複合的な要求を含む）は、
明確で構造化された形に再構成してください。
シンプルな場合はそのまま返してください。
"""


def reconstruct_query(query: str, config: OllamaConfig) -> QueryComplexityResult:
    """日本語クエリを評価し、必要であれば再構成する。"""
    client = ollama.Client(host=config.base_url)
    schema = QueryComplexityResult.model_json_schema()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"次のクエリを分析してください:\n{query}",
        },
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
            return QueryComplexityResult.model_validate(data)
        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                # 最終リトライ失敗時はフォールバック
                return QueryComplexityResult(
                    is_complex=False,
                    reasoning=f"評価失敗 ({e})",
                    reconstructed_query=query,
                )
    # 到達しないが型チェックのため
    return QueryComplexityResult(
        is_complex=False, reasoning="評価失敗", reconstructed_query=query
    )
