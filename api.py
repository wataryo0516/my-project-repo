"""text_to_cypher API サーバー

使用例:
    uvicorn api:app --host 0.0.0.0 --port 8000
    python api.py

エンドポイント:
    GET  /        UI画面
    POST /query  {"query": "山田さんの友人を全員取得して"}
"""
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.text_to_cypher.config import load_config
from src.text_to_cypher.pipeline import TextToCypherPipeline

app = FastAPI(title="text_to_cypher API", version="0.1.0")

_pipeline: TextToCypherPipeline | None = None


def get_pipeline() -> TextToCypherPipeline:
    global _pipeline
    if _pipeline is None:
        config = load_config("config.yaml")
        _pipeline = TextToCypherPipeline(config)
    return _pipeline


class QueryRequest(BaseModel):
    query: str
    verbose: bool = False


class QueryResponse(BaseModel):
    cypher: str


_HTML = """<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Text to Cypher</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Segoe UI', sans-serif; background: #0f172a; color: #e2e8f0; min-height: 100vh; display: flex; align-items: center; justify-content: center; }
    .container { width: 100%; max-width: 800px; padding: 2rem; }
    h1 { font-size: 1.8rem; font-weight: 700; margin-bottom: 0.5rem; color: #f8fafc; }
    .subtitle { color: #94a3b8; margin-bottom: 2rem; font-size: 0.9rem; }
    label { display: block; font-size: 0.85rem; color: #94a3b8; margin-bottom: 0.4rem; font-weight: 500; }
    textarea {
      width: 100%; padding: 0.75rem 1rem; border: 1px solid #334155;
      border-radius: 8px; background: #1e293b; color: #f1f5f9;
      font-size: 1rem; resize: vertical; min-height: 80px;
      transition: border-color 0.2s;
    }
    textarea:focus { outline: none; border-color: #6366f1; }
    .options { display: flex; align-items: center; gap: 0.5rem; margin: 0.75rem 0 1rem; }
    .options input[type=checkbox] { width: 16px; height: 16px; accent-color: #6366f1; cursor: pointer; }
    .options label { margin: 0; cursor: pointer; color: #cbd5e1; font-size: 0.9rem; }
    button {
      width: 100%; padding: 0.75rem; background: #6366f1; color: #fff;
      border: none; border-radius: 8px; font-size: 1rem; font-weight: 600;
      cursor: pointer; transition: background 0.2s;
    }
    button:hover { background: #4f46e5; }
    button:disabled { background: #334155; cursor: not-allowed; }
    .result-box { margin-top: 1.5rem; }
    .result-label { font-size: 0.85rem; color: #94a3b8; font-weight: 500; margin-bottom: 0.4rem; }
    pre {
      background: #1e293b; border: 1px solid #334155; border-radius: 8px;
      padding: 1rem; overflow-x: auto; white-space: pre-wrap; word-break: break-all;
      font-size: 0.9rem; color: #a5f3fc; font-family: 'Consolas', monospace;
      min-height: 60px;
    }
    .error { color: #f87171; }
    .spinner { display: inline-block; width: 18px; height: 18px; border: 3px solid #ffffff55; border-top-color: #fff; border-radius: 50%; animation: spin 0.7s linear infinite; vertical-align: middle; margin-right: 6px; }
    @keyframes spin { to { transform: rotate(360deg); } }
  </style>
</head>
<body>
  <div class="container">
    <h1>Text → Cypher</h1>
    <p class="subtitle">日本語クエリから Cypher クエリを生成します</p>

    <label for="query">日本語クエリ</label>
    <textarea id="query" placeholder="例: 山田さんの友人を全員取得して"></textarea>

    <div class="options">
      <input type="checkbox" id="verbose">
      <label for="verbose">詳細ログを表示 (verbose)</label>
    </div>

    <button id="btn" onclick="runQuery()">生成する</button>

    <div class="result-box" id="result-box" style="display:none">
      <div class="result-label">生成された Cypher クエリ</div>
      <pre id="result"></pre>
    </div>
  </div>

  <script>
    async function runQuery() {
      const query = document.getElementById('query').value.trim();
      if (!query) return;
      const verbose = document.getElementById('verbose').checked;
      const btn = document.getElementById('btn');
      const resultBox = document.getElementById('result-box');
      const result = document.getElementById('result');

      btn.disabled = true;
      btn.innerHTML = '<span class="spinner"></span>生成中...';
      resultBox.style.display = 'none';
      result.className = '';

      try {
        const res = await fetch('/query', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query, verbose }),
        });
        const data = await res.json();
        resultBox.style.display = 'block';
        if (res.ok) {
          result.textContent = data.cypher;
        } else {
          result.className = 'error';
          result.textContent = 'エラー: ' + (data.detail || JSON.stringify(data));
        }
      } catch (e) {
        resultBox.style.display = 'block';
        result.className = 'error';
        result.textContent = '通信エラー: ' + e.message;
      } finally {
        btn.disabled = false;
        btn.textContent = '生成する';
      }
    }

    document.getElementById('query').addEventListener('keydown', function(e) {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') runQuery();
    });
  </script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def ui() -> HTMLResponse:
    return HTMLResponse(content=_HTML)


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    pipeline = get_pipeline()
    try:
        cypher = pipeline.run(request.query, verbose=request.verbose)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    return QueryResponse(cypher=cypher)


if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=False)
