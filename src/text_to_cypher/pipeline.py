from .config import AppConfig, load_config
from .schema import SchemaFetcher
from .reconstructor import reconstruct_query
from .generator import generate_cypher
from .validator import CypherValidator

MAX_VALIDATION_RETRIES = 3


class TextToCypherPipeline:
    def __init__(self, config: AppConfig | None = None):
        self.config = config or load_config()

    def run(self, japanese_query: str, verbose: bool = False) -> str:
        """日本語クエリからCypherクエリを生成して返す。

        Args:
            japanese_query: 日本語のクエリ文字列
            verbose: 中間ステップを標準出力に表示するか

        Returns:
            有効なCypherクエリ文字列

        Raises:
            RuntimeError: 生成・バリデーションが最大リトライ後も失敗した場合
        """
        # Step 1: Neo4jスキーマ取得
        if verbose:
            print("[1/4] Neo4jスキーマを取得中...")
        with SchemaFetcher(self.config.neo4j) as fetcher:
            schema = fetcher.fetch()
            schema_str = fetcher.to_prompt_string(schema)

        if verbose:
            print(schema_str)

        # Step 2: クエリ複雑度評価 + 再構成
        if verbose:
            print("\n[2/4] クエリを評価・再構成中...")
        complexity = reconstruct_query(japanese_query, self.config.ollama)

        if verbose:
            print(f"  複雑: {complexity.is_complex}")
            print(f"  理由: {complexity.reasoning}")
            print(f"  再構成後クエリ: {complexity.reconstructed_query}")

        effective_query = complexity.reconstructed_query

        # Step 3 & 4: Cypher生成 → バリデーション（最大MAX_VALIDATION_RETRIES回）
        if verbose:
            print("\n[3/4] Cypherクエリを生成・バリデーション中...")

        error_feedback: str | None = None
        with CypherValidator(self.config.neo4j) as validator:
            for attempt in range(MAX_VALIDATION_RETRIES):
                if verbose and attempt > 0:
                    print(f"  リトライ {attempt}/{MAX_VALIDATION_RETRIES - 1}...")

                output, gen_error = generate_cypher(
                    effective_query,
                    schema_str,
                    self.config.ollama,
                    error_feedback=error_feedback,
                )

                if output is None:
                    raise RuntimeError(f"Cypher生成失敗: {gen_error}")

                if verbose:
                    print(f"  生成されたCypher: {output.cypher}")

                is_valid, val_error = validator.validate(output.cypher)

                if is_valid:
                    if verbose:
                        print("\n[4/4] バリデーション成功")
                    return output.cypher

                if verbose:
                    print(f"  バリデーションエラー: {val_error}")

                error_feedback = val_error

        raise RuntimeError(
            f"最大リトライ回数({MAX_VALIDATION_RETRIES})に達しました。"
            f"最後のエラー: {error_feedback}"
        )
