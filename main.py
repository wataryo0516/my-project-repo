"""text_to_cypher CLI

使用例:
    python main.py "山田さんの友人を全員取得して"
    python main.py --verbose "東京に住む30歳以上のユーザーを検索"
    python main.py --config my_config.yaml "商品Aを購入した顧客を取得"
"""
import argparse
import sys

from src.text_to_cypher.config import load_config
from src.text_to_cypher.pipeline import TextToCypherPipeline


def main():
    parser = argparse.ArgumentParser(
        description="日本語クエリからCypherクエリを生成します"
    )
    parser.add_argument("query", help="日本語クエリ文字列")
    parser.add_argument(
        "--config", default="config.yaml", help="設定ファイルパス (デフォルト: config.yaml)"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="処理ステップを表示する"
    )
    args = parser.parse_args()

    try:
        config = load_config(args.config)
        pipeline = TextToCypherPipeline(config)
        cypher = pipeline.run(args.query, verbose=args.verbose)
        print("\n=== 生成されたCypherクエリ ===")
        print(cypher)
    except RuntimeError as e:
        print(f"エラー: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n中断されました", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
