from pydantic import BaseModel, Field


class CoraPaper(BaseModel):
    paper_id: int = Field(description="論文の一意なID")
    subject: str = Field(description="論文のカテゴリ（7種類）")
    features: list[int] = Field(description="1433次元の単語出現バイナリベクトル")


class CoraCitation(BaseModel):
    source_id: int = Field(description="引用元の論文ID")
    target_id: int = Field(description="引用先の論文ID")


class QueryComplexityResult(BaseModel):
    is_complex: bool = Field(description="クエリが複雑かどうか")
    reasoning: str = Field(description="判断の理由")
    reconstructed_query: str = Field(
        description="再構成後のクエリ。複雑でない場合は元のクエリをそのまま返す"
    )


class CypherQueryOutput(BaseModel):
    cypher: str = Field(description="生成されたCypherクエリ文")
    explanation: str = Field(description="クエリの説明")
