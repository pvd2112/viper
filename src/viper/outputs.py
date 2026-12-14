"""Declare the outputs a stage promises to write."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from ._schema import ProtocolModel, RelPath
from .artifact_values import FileObject
from .ids import OutputName, StageId
from .references import CallableRef
from .roles import DataRole

REPO_REL_PATH = TypeAdapter(RelPath)
_Loader = Callable[[FileObject], Any] | Callable[[Mapping[RelPath, FileObject]], Any]


class OutputDraft(BaseModel):
    """Hold a declared output before protocol freezing."""

    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        extra="forbid",
        frozen=True,
    )

    kind: Literal["file", "bundle"] = "file"
    path: RelPath
    loader: _Loader | None = None
    data_role: DataRole

    @model_validator(mode="after")
    def validate_loader(self) -> Self:
        """Require a workspace loader for structured bundles."""
        if self.kind == "bundle" and self.loader is None:
            raise ValueError("bundle outputs require an explicit loader")
        return self


class OutputSpec(ProtocolModel):
    """Pin a workspace loader or record the built-in file check as null."""

    kind: Literal["file", "bundle"] = "file"
    path: RelPath = Field(
        description="Declared output path; StageContext supplies its local write path."
    )
    relative_path: RelPath = Field(
        description="Output path chosen by the stage author before run namespacing."
    )
    loader: CallableRef | None
    data_role: DataRole

    @model_validator(mode="after")
    def validate_storage_path(self) -> Self:
        """Require the run-owned path to end at the declared output path."""
        if self.kind == "bundle" and self.loader is None:
            raise ValueError("bundle outputs require an explicit loader")
        if not self.path.endswith(f"/{self.relative_path}"):
            raise ValueError("output storage path differs from its declared path")
        return self


def output(
    *,
    file_name: str | None = None,
    path: RelPath | None = None,
    loader: _Loader | None = None,
    data_role: DataRole,
    kind: Literal["file", "bundle"] = "file",
) -> OutputDraft:
    """Declare an output. VIPER verifies ordinary files by content.

    Use file_name for a single filename and path for nested paths or bundles.
    Supply a loader to validate a file format or reconstruct a value.
    Bundles and resume_state require an explicit loader.
    """
    if file_name is not None:
        if path is not None:
            raise ValueError("supply exactly one of file_name or path")
        if kind != "file" or "/" in file_name or "\\" in file_name:
            raise ValueError("use path for nested paths or bundles")
        path = file_name
    if path is None:
        raise ValueError("supply exactly one of file_name or path")
    return OutputDraft(
        kind=kind,
        path=path,
        loader=loader,
        data_role=data_role,
    )


def run_output_path(
    *,
    stage_id: StageId,
    output_name: OutputName,
    relative_path: RelPath,
) -> RelPath:
    """Generate the run-relative path owned by one named stage output."""
    return REPO_REL_PATH.validate_python(
        f"artifacts/{stage_id}/{output_name}/{relative_path}"
    )


__all__ = [
    "OutputDraft",
    "OutputSpec",
    "output",
    "run_output_path",
]
