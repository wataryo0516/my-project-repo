"""CORAデータセットのダウンロードと読み込み。

CORAデータセット:
  - 2708論文ノード、5429引用エッジ
  - cora.content: <paper_id> <feature_1> ... <feature_1433> <subject>
  - cora.cites:   <citing_paper_id> <cited_paper_id>
"""
import io
import tarfile
from pathlib import Path

import requests

from .models import CoraCitation, CoraPaper

CORA_URL = "https://linqs-data.soe.ucsc.edu/public/lbc/cora.tgz"
DOWNLOAD_TIMEOUT = 60  # seconds


def download_cora(cache_dir: Path) -> Path:
    """CORAデータセットをダウンロードして展開する。キャッシュ済みなら再利用。"""
    cache_dir.mkdir(parents=True, exist_ok=True)
    content_path = cache_dir / "cora.content"
    cites_path = cache_dir / "cora.cites"

    if content_path.exists() and cites_path.exists():
        return cache_dir

    print(f"CORAデータセットをダウンロード中: {CORA_URL}")
    response = requests.get(CORA_URL, timeout=DOWNLOAD_TIMEOUT)
    response.raise_for_status()

    with tarfile.open(fileobj=io.BytesIO(response.content), mode="r:gz") as tar:
        for member in tar.getmembers():
            filename = Path(member.name).name
            if filename in ("cora.content", "cora.cites"):
                f = tar.extractfile(member)
                if f is not None:
                    (cache_dir / filename).write_bytes(f.read())

    return cache_dir


def load_papers(data_dir: Path) -> list[CoraPaper]:
    """cora.content を読み込み CoraPaper のリストを返す。"""
    papers: list[CoraPaper] = []
    content_path = data_dir / "cora.content"
    with content_path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 3:
                continue
            paper_id = int(parts[0])
            subject = parts[-1]
            features = [int(x) for x in parts[1:-1]]
            papers.append(CoraPaper(paper_id=paper_id, subject=subject, features=features))
    return papers


def load_citations(data_dir: Path) -> list[CoraCitation]:
    """cora.cites を読み込み CoraCitation のリストを返す。"""
    citations: list[CoraCitation] = []
    cites_path = data_dir / "cora.cites"
    with cites_path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) != 2:
                continue
            citing, cited = int(parts[0]), int(parts[1])
            citations.append(CoraCitation(source_id=citing, target_id=cited))
    return citations


def load_cora(cache_dir: Path | str = "data/cora") -> tuple[list[CoraPaper], list[CoraCitation]]:
    """CORAデータセットをダウンロードして読み込む。

    Returns:
        (papers, citations) のタプル
    """
    data_dir = download_cora(Path(cache_dir))
    papers = load_papers(data_dir)
    citations = load_citations(data_dir)
    return papers, citations
