from neo4j import GraphDatabase
from .config import Neo4jConfig


class SchemaFetcher:
    def __init__(self, config: Neo4jConfig):
        self._driver = GraphDatabase.driver(
            config.uri, auth=(config.user, config.password)
        )

    def close(self):
        self._driver.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def fetch(self) -> dict:
        """Neo4jからラベル・リレーションシップ・プロパティを取得する。"""
        with self._driver.session() as session:
            labels = [r["label"] for r in session.run("CALL db.labels()")]
            rel_types = [
                r["relationshipType"]
                for r in session.run("CALL db.relationshipTypes()")
            ]
            properties = [
                r["propertyKey"]
                for r in session.run("CALL db.propertyKeys()")
            ]
            node_props = self._fetch_node_properties(session, labels)

        return {
            "labels": labels,
            "relationship_types": rel_types,
            "properties": properties,
            "node_properties": node_props,
        }

    def _fetch_node_properties(
        self, session, labels: list[str]
    ) -> dict[str, list[str]]:
        """各ノードラベルのプロパティキーを取得する。"""
        result: dict[str, list[str]] = {}
        for label in labels:
            query = f"MATCH (n:`{label}`) UNWIND keys(n) AS k RETURN DISTINCT k LIMIT 50"
            keys = [r["k"] for r in session.run(query)]
            result[label] = keys
        return result

    def to_prompt_string(self, schema: dict) -> str:
        """スキーマをLLMプロンプト用の文字列に変換する。"""
        lines = ["=== グラフスキーマ ==="]
        lines.append(f"ノードラベル: {', '.join(schema['labels']) or 'なし'}")
        lines.append(
            f"リレーションシップタイプ: {', '.join(schema['relationship_types']) or 'なし'}"
        )
        lines.append("\nノードごとのプロパティ:")
        for label, props in schema["node_properties"].items():
            lines.append(f"  ({label}): {', '.join(props) or 'なし'}")
        return "\n".join(lines)
