from pydantic import BaseModel, Field


class QueryComplexityResult(BaseModel):
    is_complex: bool = Field(description="クエリが複雑かどうか")
    reasoning: str = Field(description="判断の理由")
    reconstructed_query: str = Field(
        description="再構成後のクエリ。複雑でない場合は元のクエリをそのまま返す"
    )


class CypherQueryOutput(BaseModel):
    cypher: str = Field(description="生成されたCypherクエリ文")
    explanation: str = Field(description="クエリの説明")
