実装完了です。作成したファイルの構成と使い方をまとめます。

---

## 作成したファイル構成

```
text_to_cypher/
├── .devcontainer/
│   ├── devcontainer.json      # VS Code devcontainer (Python 3.12)
│   └── docker-compose.yml     # devcontainer用 (Neo4j + Pythonコンテナ)
├── docker-compose.yml         # Neo4j単体起動用
├── src/text_to_cypher/
│   ├── config.py              # 設定読み込み (pydantic-settings)
│   ├── models.py              # Pydantic出力モデル
│   ├── schema.py              # Neo4jスキーマ自動取得
│   ├── reconstructor.py       # 複雑クエリの再構成
│   ├── generator.py           # Cypher生成 (LLM + retry x3)
│   ├── validator.py           # Cypher実行バリデーション
│   └── pipeline.py            # パイプライン統合
├── main.py                    # CLI
├── requirements.txt
└── config.yaml
```

## 起動手順

```bash
# 1. Neo4j起動
docker compose up -d

# 2. Ollamaモデル準備 (Windows側)
ollama pull qwen2.5:14b

# 3. 依存パッケージインストール
pip install -r requirements.txt

# 4. 実行
python main.py --verbose "山田さんの友人を全員取得して"
```

## パイプラインの流れ

| ステップ | 処理 |
|---|---|
| [1] | Neo4jスキーマ自動取得 (ラベル・リレーション・プロパティ) |
| [2] | クエリ複雑度評価 → 複雑なら再構成 |
| [3] | Cypher生成 (Pydantic検証 + 最大3回retry) |
| [4] | Neo4jで実際に実行バリデーション → エラー時はLLMにフィードバックして再生成 (最大3回) |

書き込みクエリ (CREATE/MERGE等) は `EXPLAIN` で構文チェックのみ行い、データを変更しません。