"""Compiled run reports: the markdown executive summary of a recorded run."""
from __future__ import annotations

import os
import time

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from src.api.admission_control import require_admission
from src.observability.reporting.artifact_repository import RunArtifactRepository
from src.observability.reporting.history_query import sanitize_id
from src.observability.reporting.review_record_reader import (
    DEFAULT_CHUNK_BYTES,
    MAX_CHUNK_BYTES,
    LineTooLongError,
    NoRecordError,
    NotAPlainFileError,
    OffsetInsideLineError,
    OffsetPastEndError,
    UnknownRunError,
    read_chunk,
)

router = APIRouter(dependencies=[Depends(require_admission)])

# What a refused read answers. The words name no path on the host.
_REFUSALS = {
    ValueError: (400, "Invalid run id."),
    NotAPlainFileError: (400, "The run folder or the record is not a plain file."),
    OffsetInsideLineError: (400, "The offset is not the start of a line."),
    UnknownRunError: (404, "No run with this id."),
    NoRecordError: (404, "This run has no review record. Start the run with --review-record, or set OBS_REVIEW_RECORD=1."),
    OffsetPastEndError: (416, "The offset is past the end of the record."),
    LineTooLongError: (500, "A line of the record is longer than the server sends."),
}


@router.get("/api/v1/observability/history/runs/{run_id}/report")
async def get_run_report(run_id: str):  # noqa: ANN201  # a return annotation would change the pinned OpenAPI document
    """Helper endpoint to dynamically retrieve compile run report markdown."""
    try:
        run_id = sanitize_id(run_id)
        repo = RunArtifactRepository()
        report_path = repo.resolve_path(run_id, "report_md")
        if os.path.exists(report_path):
            with open(report_path, "r", encoding="utf-8") as f:
                return Response(content=f.read(), media_type="text/markdown")
        else:
            return Response(
                content="# Executive Summary Run Report\n\nNo compiled markdown report found for this run.",
                media_type="text/markdown",
            )
    except Exception as e:  # noqa: BLE001  # any failure to load the report is rendered into the markdown body, not raised
        return Response(content=f"# Error\n\nFailed to load run report: {e}", media_type="text/markdown")


@router.get("/api/v1/observability/history/runs/{run_id}/review-record")
def get_run_review_record(  # noqa: ANN201  # a return annotation would become a response model in the pinned OpenAPI document
    run_id: str,
    offset: int = Query(0, ge=0),
    max_bytes: int = Query(DEFAULT_CHUNK_BYTES, ge=1, le=MAX_CHUNK_BYTES),
):
    """The run's review record from a byte offset: the file's own bytes, whole JSON lines only, while the run goes or after it.

    Headers: X-Next-Offset (ask from here next), X-File-Size (when this answer was read), X-Record-State (open or closed), X-Close-Reason (when closed:
    shutdown or size_cap), X-Idle-Seconds (since the file last changed; a killed run stays open and only grows idle), X-Later-Files (true when the run folder
    also holds a second record, which this route does not serve). Stop asking when the state is closed AND X-Next-Offset equals X-File-Size. A half-written
    last line gives no bytes and the same offset back. A first line longer than max_bytes is sent alone.
    """
    try:
        chunk = read_chunk(RunArtifactRepository().base_dir, run_id, offset, max_bytes, now=time.time())
    except tuple(_REFUSALS) as error:
        status, detail = next(answer for kind, answer in _REFUSALS.items() if isinstance(error, kind))
        raise HTTPException(status_code=status, detail=detail) from None
    headers = {
        "X-Next-Offset": str(chunk.next_offset),
        "X-File-Size": str(chunk.file_size),
        "X-Record-State": "closed" if chunk.closed else "open",
        "X-Idle-Seconds": f"{chunk.idle_seconds:.1f}",
        "X-Later-Files": "true" if chunk.later_files else "false",
        "Cache-Control": "no-store",
    }
    if chunk.close_reason is not None:
        headers["X-Close-Reason"] = chunk.close_reason
    return Response(content=chunk.data, media_type="application/x-ndjson", headers=headers)
