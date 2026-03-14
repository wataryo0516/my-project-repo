import re
from neo4j import GraphDatabase
from neo4j.exceptions import CypherSyntaxError, ClientError
from .config import Neo4jConfig

_READ_PATTERN = re.compile(r"^\s*(MATCH|OPTIONAL\s+MATCH|CALL|WITH|RETURN)", re.IGNORECASE)
_WRITE_PATTERN = re.compile(r"\b(CREATE|MERGE|SET|DELETE|DETACH\s+DELETE|REMOVE)\b", re.IGNORECASE)


class CypherValidator:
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

    def validate(self, cypher: str) -> tuple[bool, str | None]:
        """Cypherを実行してバリデーションする。

        Returns:
            (is_valid, error_message)
        """
        if _is_write_query(cypher):
            return self._validate_with_explain(cypher)
        else:
            return self._validate_with_execution(cypher)

    def _validate_with_explain(self, cypher: str) -> tuple[bool, str | None]:
        """書き込みクエリはEXPLAINで構文チェックのみ行う（データ変更しない）。"""
        explain_query = f"EXPLAIN {cypher}"
        with self._driver.session() as session:
            try:
                session.run(explain_query).consume()
                return True, None
            except (CypherSyntaxError, ClientError) as e:
                return False, str(e)
            except Exception as e:
                return False, f"予期しないエラー: {e}"

    def _validate_with_execution(self, cypher: str) -> tuple[bool, str | None]:
        """読み取りクエリはLIMIT 1を付加して実際に実行する。"""
        safe_query = _add_limit(cypher)
        with self._driver.session() as session:
            try:
                session.run(safe_query).consume()
                return True, None
            except (CypherSyntaxError, ClientError) as e:
                return False, str(e)
            except Exception as e:
                return False, f"予期しないエラー: {e}"


def _is_write_query(cypher: str) -> bool:
    return bool(_WRITE_PATTERN.search(cypher))


def _add_limit(cypher: str) -> str:
    """既にLIMITがなければ LIMIT 1 を末尾に付加する。"""
    if re.search(r"\bLIMIT\b", cypher, re.IGNORECASE):
        return cypher
    # セミコロンを取り除いて付加
    clean = cypher.rstrip().rstrip(";")
    return f"{clean} LIMIT 1"
