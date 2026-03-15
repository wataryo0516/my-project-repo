"""CORAデータセットをNeo4jコンテナに読み込むスクリプト。

使用例:
    python scripts/load_cora.py
    python scripts/load_cora.py --config config.yaml --cache-dir data/cora
    python scripts/load_cora.py --clear  # 既存データを削除してから書き込む
"""
import argparse
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.text_to_cypher.config import load_config
from src.text_to_cypher.cora_loader import load_cora
from src.text_to_cypher.cora_writer import CoraWriter


def main() -> None:
    parser = argparse.ArgumentParser(description="CORAデータセットをNeo4jに書き込みます")
    parser.add_argument(
        "--config", default="config.yaml", help="設定ファイルパス (デフォルト: config.yaml)"
    )
    parser.add_argument(
        "--cache-dir", default="data/cora", help="データキャッシュディレクトリ (デフォルト: data/cora)"
    )
    parser.add_argument(
        "--clear", action="store_true", help="書き込み前にNeo4jの既存PaperノードをすべてDETACH DELETE"
    )
    args = parser.parse_args()

    # 設定読み込み
    config = load_config(args.config)

    # CORAデータ読み込み（なければダウンロード）
    print("=== CORAデータセットを読み込み中 ===")
    papers, citations = load_cora(args.cache_dir)
    print(f"  論文数: {len(papers)}")
    print(f"  引用数: {len(citations)}")

    # Neo4jへ書き込み
    print("\n=== Neo4jへ書き込み中 ===")
    with CoraWriter(config.neo4j) as writer:
        if args.clear:
            print("  既存のPaperノードを削除中...")
            writer.clear_cora()

        print("  Paperノードを書き込み中...")
        n_papers = writer.write_papers(papers)

        print("  CITESエッジを書き込み中...")
        n_citations = writer.write_citations(citations)

    print(f"\n=== 完了 ===")
    print(f"  書き込んだPaperノード: {n_papers}")
    print(f"  書き込んだCITESエッジ: {n_citations}")
    print(f"  Neo4j Browser: http://localhost:7474")


if __name__ == "__main__":
    main()
