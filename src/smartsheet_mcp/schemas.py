from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field
from pydantic import field_validator
from pydantic import model_validator


IdType = str


class Auth(BaseModel):
    access_token: Optional[str] = None

    model_config = ConfigDict(extra="forbid")


class Pagination(BaseModel):
    page_size: Optional[int] = Field(default=100, ge=1, le=500)
    page: Optional[int] = Field(default=1, ge=1)

    model_config = ConfigDict(extra="forbid")


class CellValue(BaseModel):
    column_id: IdType
    value: Optional[Any] = None
    formula: Optional[str] = None
    strict: bool = False

    @field_validator("column_id", mode="before")
    @classmethod
    def _coerce_column_id(cls, v: Any) -> str:
        return str(v) if v is not None else v

    model_config = ConfigDict(extra="forbid")


class RowPatch(BaseModel):
    row_id: Optional[IdType] = Field(default=None, description="Existing row id for updates")
    to_top: bool = False
    to_bottom: bool = False
    parent_id: Optional[IdType] = None
    cells: List[CellValue] = Field(default_factory=list)

    @field_validator("row_id", "parent_id", mode="before")
    @classmethod
    def _coerce_optional_ids(cls, v: Any) -> Optional[str]:
        return str(v) if v is not None else None

    model_config = ConfigDict(extra="forbid")


class ColumnSpec(BaseModel):
    title: str
    type: str
    index: int = Field(ge=0)
    options: Optional[List[str]] = None

    model_config = ConfigDict(extra="forbid")


class SheetsListRequest(BaseModel):
    auth: Optional[Auth] = None

    model_config = ConfigDict(extra="forbid")


class SheetsGetRequest(BaseModel):
    auth: Optional[Auth] = None
    sheet_id: IdType
    level: Literal["meta", "full"] = "meta"
    include: Optional[List[str]] = None
    pagination: Optional[Pagination] = None

    @field_validator("sheet_id", mode="before")
    @classmethod
    def _coerce_sheet_id(cls, v: Any) -> str:
        return str(v)

    model_config = ConfigDict(extra="forbid")


class ColumnsListRequest(BaseModel):
    auth: Optional[Auth] = None
    sheet_id: IdType

    @field_validator("sheet_id", mode="before")
    @classmethod
    def _coerce_sheet_id(cls, v: Any) -> str:
        return str(v)

    model_config = ConfigDict(extra="forbid")


class ColumnsCreateRequest(BaseModel):
    auth: Optional[Auth] = None
    sheet_id: IdType
    columns: List[ColumnSpec]

    @model_validator(mode="after")
    def _validate_column_indexes(self) -> "ColumnsCreateRequest":
        if not self.columns:
            return self
        first_index = self.columns[0].index
        for col in self.columns[1:]:
            if col.index != first_index:
                raise ValueError(
                    f"All columns must use the same index; found {col.index} but first was {first_index}"
                )
        return self

    @field_validator("sheet_id", mode="before")
    @classmethod
    def _coerce_sheet_id(cls, v: Any) -> str:
        return str(v)

    model_config = ConfigDict(extra="forbid")


class RowsMutateRequest(BaseModel):
    auth: Optional[Auth] = None
    sheet_id: IdType
    rows: List[RowPatch]

    @field_validator("sheet_id", mode="before")
    @classmethod
    def _coerce_sheet_id(cls, v: Any) -> str:
        return str(v)

    model_config = ConfigDict(extra="forbid")


class RowsDeleteRequest(BaseModel):
    auth: Optional[Auth] = None
    sheet_id: IdType
    row_ids: List[IdType]
    ignore_not_found: bool = True

    @field_validator("sheet_id", mode="before")
    @classmethod
    def _coerce_sheet_id(cls, v: Any) -> str:
        return str(v)

    @field_validator("row_ids", mode="before")
    @classmethod
    def _coerce_row_ids(cls, v: Any) -> List[str]:
        return [str(item) for item in v] if v is not None else v

    model_config = ConfigDict(extra="forbid")


class RowsFindRequest(BaseModel):
    auth: Optional[Auth] = None
    sheet_id: IdType
    column_id: Optional[IdType] = None
    column_title: Optional[str] = None
    value: Any
    match: Literal["equals", "contains"] = "equals"
    page_size: Optional[int] = Field(default=500, ge=1, le=500)

    @field_validator("sheet_id", mode="before")
    @classmethod
    def _coerce_sheet_id(cls, v: Any) -> str:
        return str(v)

    @field_validator("column_id", mode="before")
    @classmethod
    def _coerce_column_id(cls, v: Any) -> Optional[str]:
        return str(v) if v is not None else None

    model_config = ConfigDict(extra="forbid")


class MCPRequest(BaseModel):
    tool: str
    params: Dict[str, Any]

    model_config = ConfigDict(extra="forbid")


@dataclass
class ToolResult:
    data: Dict[str, Any]
    rate_limit: Optional[Dict[str, Optional[int]]]
    request_id: Optional[str] = None
