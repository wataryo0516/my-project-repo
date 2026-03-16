## ファイル構成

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

# 問題１
vscodeでollamaやpydanticのインポートが解決されない。
---

## 実施した修正

### 1. 仮想環境 `.venv` の作成とパッケージインストール
```
.venv/Scripts/python  ← VS Codeが使うべきインタープリタ
```
`ollama`, `neo4j`, `pydantic`, `pydantic-settings`, `pyyaml` を全てインストール済みです。

### 2. `.vscode/settings.json` でインタープリタを固定
```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/Scripts/python.exe",
  "python.analysis.extraPaths": ["${workspaceFolder}/src"]
}
```
`python.analysis.extraPaths` に `src/` を追加したことで、`from text_to_cypher.xxx import ...` の解決もできます。

### 3. `pyproject.toml` + editable install で `src` をパスに登録
`pip install -e .` により `.venv` 内に `src/text_to_cypher` がパッケージとして認識されています。

---

VS Codeを再起動（またはウィンドウのリロード `Ctrl+Shift+P` → **Reload Window**）すると、インポートエラーが解消されます.

# 機能追加１
論文の引用関係についてのデータセット'CORA'を読み込み、グラフデータベースとしてneo4jコンテナに書き込む機能を実装してください。

---

## 実装内容

### 追加・変更したファイル

| ファイル | 役割 |
|---|---|
| `src/text_to_cypher/models.py` | `CoraPaper` / `CoraCitation` Pydanticモデルを追加 |
| `src/text_to_cypher/cora_loader.py` | ダウンロード・パース処理 |
| `src/text_to_cypher/cora_writer.py` | Neo4jへのバッチ書き込み |
| `scripts/load_cora.py` | 実行スクリプト |
| `requirements.txt` | `requests>=2.31.0` を追加 |

### グラフスキーマ

```
(:Paper {paper_id: int, subject: str, features: list[int]})-[:CITES]->(:Paper)
```

- **Paper**: 2,708ノード、7カテゴリ（`Case_Based`, `Neural_Networks` 等）、1,433次元の特徴量
- **CITES**: 5,429エッジ（引用関係）

### 実行方法

```bash
# Neo4jコンテナを起動
docker compose up -d neo4j

# 依存関係をインストール
pip install -r requirements.txt

# CORAをダウンロードしてNeo4jに書き込む
python scripts/load_cora.py

# 既存データをクリアしてから書き込む場合
python scripts/load_cora.py --clear
```

### 設計ポイント

- **バッチ処理**: 500件ずつ `UNWIND` でバッチMERGEし、メモリ効率を確保
- **無限ループ防止**: `MAX_BATCHES = 10_000` の上限を設定（CLAUDE.md準拠）
- **キャッシュ**: `data/cora/` にファイルが存在すれば再ダウンロードしない
- **インデックス**: `paper_id` に自動でインデックスを作成（CITES書き込み時のMATCHを高速化）

# 問題２
neo4jコンテナは実行中ですが、load_cora.pyを実行したところ、次のエラーが発生しました。
neo4j.exceptions.ServiceUnavailable: Couldn't connect to localhost:7687 (resolved to ('[::1]:7687', '127.0.0.1:7687')):
Failed to establish connection to ResolvedIPv6Address(('::1', 7687, 0, 0)) (reason [Errno 111] Connection refused)
Failed to establish connection to ResolvedIPv4Address(('127.0.0.1', 7687)) (reason [Errno 111] Connection refused)

原因が分かりました。

**問題:** スクリプトをdevcontainer内から実行しています。devcontainer内での`localhost`はコンテナ自身を指すため、Neo4jコンテナ(`neo4j:7687`)には繋がりません。

**解決策:** devcontainer内からはDockerネットワーク上のサービス名`neo4j`でアクセスする必要があります。

`config.yaml`のURIを修正します。

ただし、ホストから実行する場合は`localhost:7687`が正しいので、**devcontainer用とホスト用で設定を分けるか**、環境変数で切り替えるのがベストです。

まず最も簡単な方法: `config.yaml`のURIをdevcontainer内で動くように変更します。

# 機能追加２
`main.py`に定義したmain関数をAPI化して、適当なポートに対して日本語クエリを送信すれば、cypher文が返るようにしてください。

`api.py` を作成しました。使い方は以下の通りです。

**起動**
```bash
# プロジェクトルートから
uvicorn api:app --host 0.0.0.0 --port 8000

# または
python api.py
```

**リクエスト例**
```powershell
Invoke-RestMethod -Uri http://localhost:8000/query `
  -Method POST `
  -ContentType "application/json" `
  -Body ([System.Text.Encoding]::UTF8.GetBytes('{"query": "山田さんの友人を全員取得して"}'))
```

**レスポンス例**
```json
{"cypher": "MATCH (p:Person {name: '山田'})-[:FRIEND]->(f) RETURN f"}
```

**エンドポイント仕様**
- `POST /query`
  - リクエスト: `{"query": "日本語クエリ", "verbose": false}`
  - レスポンス: `{"cypher": "生成されたCypher文"}`
  - エラー時: HTTP 500 + `{"detail": "エラーメッセージ"}`

自動生成ドキュメントは `http://localhost:8000/docs` で確認できます。

# 機能追加３
'api.py'のapiを適当なUIから操作し、クエリをUIから入力し、実行結果を表示できるように実装してください。

完成です。`api.py` に `GET /` エンドポイントを追加し、インラインHTMLでUIを提供します。

**使い方:**

```bash
python api.py
# または
uvicorn api:app --host 0.0.0.0 --port 8000
```

ブラウザで `http://localhost:8000` を開くと UI が表示されます。

**UI の機能:**
- 日本語クエリを入力するテキストエリア
- `Ctrl+Enter` でも送信可能
- verbose チェックボックス
- 生成された Cypher クエリをコードブロックで表示
- エラーは赤字で表示
- 生成中はスピナー表示