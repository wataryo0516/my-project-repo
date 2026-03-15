"""CORAデータセットをNeo4jグラフデータベースに書き込む。

グラフスキーマ:
  ノード: (:Paper {paper_id: int, subject: str, features: list[int]})
  エッジ: (:Paper)-[:CITES]->(:Paper)
"""
from neo4j import GraphDatabase

from .config import Neo4jConfig
from .models import CoraCitation, CoraPaper

BATCH_SIZE = 500
MAX_BATCHES = 10_000  # 無限ループ防止の上限（CORAは十分小さいが念のため）

_CREATE_PAPERS_QUERY = """
UNWIND $batch AS row
MERGE (p:Paper {paper_id: row.paper_id})
SET p.subject = row.subject,
    p.features = row.features
"""

_CREATE_CITATIONS_QUERY = """
UNWIND $batch AS row
MATCH (src:Paper {paper_id: row.source_id})
MATCH (tgt:Paper {paper_id: row.target_id})
MERGE (src)-[:CITES]->(tgt)
"""

_CREATE_INDEX_QUERY = "CREATE INDEX paper_id_index IF NOT EXISTS FOR (p:Paper) ON (p.paper_id)"


class CoraWriter:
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

    def _ensure_index(self, session) -> None:
        session.run(_CREATE_INDEX_QUERY)

    def write_papers(self, papers: list[CoraPaper]) -> int:
        """Paperノードをバッチ単位でMERGEする。書き込んだ件数を返す。"""
        total = 0
        with self._driver.session() as session:
            self._ensure_index(session)
            for batch_num, i in enumerate(range(0, len(papers), BATCH_SIZE)):
                if batch_num >= MAX_BATCHES:
                    break
                batch = [
                    {
                        "paper_id": p.paper_id,
                        "subject": p.subject,
                        "features": p.features,
                    }
                    for p in papers[i : i + BATCH_SIZE]
                ]
                session.run(_CREATE_PAPERS_QUERY, batch=batch)
                total += len(batch)
                print(f"  Paperノード書き込み: {total}/{len(papers)}")
        return total

    def write_citations(self, citations: list[CoraCitation]) -> int:
        """CITESエッジをバッチ単位でMERGEする。書き込んだ件数を返す。"""
        total = 0
        with self._driver.session() as session:
            for batch_num, i in enumerate(range(0, len(citations), BATCH_SIZE)):
                if batch_num >= MAX_BATCHES:
                    break
                batch = [
                    {"source_id": c.source_id, "target_id": c.target_id}
                    for c in citations[i : i + BATCH_SIZE]
                ]
                session.run(_CREATE_CITATIONS_QUERY, batch=batch)
                total += len(batch)
                print(f"  CITESエッジ書き込み: {total}/{len(citations)}")
        return total

    def clear_cora(self) -> None:
        """Paperノードと関連エッジをすべて削除する。"""
        with self._driver.session() as session:
            session.run("MATCH (p:Paper) DETACH DELETE p")
