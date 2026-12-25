"""The reader behind the review record route (TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN): whole lines inside one size,
closed only with the footer inside it, nothing reached through a link."""
from __future__ import annotations

import errno
import json
import os

import pytest

from src.observability.reporting import review_record_reader as reader

RUN = "run_1"
ROWS = [{"seq": 0, "t": 0, "type": "header"}, {"seq": 1, "t": 1, "type": "tick"}, {"seq": 2, "t": 2, "type": "tick"}]
FOOTER = {"reason": "shutdown", "seq": 3, "t": 2, "type": "footer"}


def _lines(*rows) -> bytes:
    return b"".join(json.dumps(row, sort_keys=True).encode() + b"\n" for row in rows)


def _record(base, data: bytes, run_id: str = RUN, name: str = reader.FIRST_FILE):
    folder = base / run_id
    folder.mkdir(exist_ok=True)
    (folder / name).write_bytes(data)
    return folder / name


def _read(base, offset: int = 0, max_bytes: int = reader.DEFAULT_CHUNK_BYTES, run_id: str = RUN) -> reader.RecordChunk:
    return reader.read_chunk(str(base), run_id, offset, max_bytes, now=4_000_000_000.0)


def test_chunks_are_whole_lines_and_join_to_the_file(tmp_path):
    data = _lines(*ROWS, FOOTER)
    _record(tmp_path, data)
    offset, got = 0, []
    while True:
        chunk = _read(tmp_path, offset, max_bytes=len(_lines(ROWS[0])) + 3)
        assert chunk.data.endswith(b"\n")
        got.append(chunk.data)
        offset = chunk.next_offset
        if chunk.closed and offset == chunk.file_size:
            break
    assert b"".join(got) == data
    assert chunk.close_reason == "shutdown"


def test_closed_is_said_before_the_reader_has_the_footer_so_it_stops_only_at_the_size(tmp_path):
    _record(tmp_path, _lines(*ROWS, FOOTER))
    chunk = _read(tmp_path, max_bytes=len(_lines(ROWS[0])))
    assert chunk.closed
    assert chunk.next_offset < chunk.file_size


@pytest.mark.parametrize("tail", [b'{"seq": 3, "ty', _lines(FOOTER)[:-1]])
def test_a_half_written_last_line_gives_no_bytes_the_same_offset_and_an_open_record(tmp_path, tail):
    data = _lines(*ROWS)
    _record(tmp_path, data + tail)
    first = _read(tmp_path)
    assert (first.data, first.next_offset, first.closed) == (data, len(data), False)
    again = _read(tmp_path, len(data))
    assert (again.data, again.next_offset, again.file_size) == (b"", len(data), len(data) + len(tail))


def test_an_empty_file_and_the_end_offset_give_nothing(tmp_path):
    path = _record(tmp_path, b"")
    assert (_read(tmp_path).data, _read(tmp_path).closed) == (b"", False)
    path.write_bytes(_lines(*ROWS))
    assert _read(tmp_path, path.stat().st_size).data == b""


def test_an_offset_past_the_end_or_inside_a_line_is_refused(tmp_path):
    path = _record(tmp_path, _lines(*ROWS))
    with pytest.raises(reader.OffsetPastEndError):
        _read(tmp_path, path.stat().st_size + 1)
    with pytest.raises(reader.OffsetInsideLineError):
        _read(tmp_path, 3)
    with pytest.raises(reader.OffsetPastEndError):
        _read(tmp_path, 10**30)


def test_a_first_line_longer_than_the_chunk_is_sent_alone_and_one_past_the_limit_is_refused(tmp_path, monkeypatch):
    long_row = {"type": "header", "world": "x" * 200_000}
    _record(tmp_path, _lines(long_row, *ROWS))
    assert _read(tmp_path, max_bytes=10).data == _lines(long_row)
    monkeypatch.setattr(reader, "MAX_LINE_BYTES", 100_000)
    with pytest.raises(reader.LineTooLongError):
        _read(tmp_path, max_bytes=10)


def test_the_long_line_is_read_no_further_than_the_block_that_ends_it(tmp_path, monkeypatch):
    long_row = {"type": "header", "world": "x" * 200_000}
    _record(tmp_path, _lines(long_row, *([ROWS[1]] * 50_000)))
    furthest = []
    real = os.pread
    monkeypatch.setattr(reader.os, "pread", lambda fd, length, offset: furthest.append((offset, length)) or real(fd, length, offset))
    _read(tmp_path, max_bytes=10)
    before_footer_check = furthest[:-1]  # the last read is the tail, for the footer
    assert max(offset + length for offset, length in before_footer_check) <= len(_lines(long_row)) + reader._LINE_BLOCK_BYTES


def test_only_a_known_footer_reason_goes_out(tmp_path):
    _record(tmp_path, _lines({"reason": "a\r\nSet-Cookie: x", "type": "footer"}))
    assert _read(tmp_path).close_reason == "unknown"


def test_a_second_record_is_named_and_not_served(tmp_path):
    _record(tmp_path, _lines(*ROWS))
    assert not _read(tmp_path).later_files
    _record(tmp_path, _lines(FOOTER), name=reader.SECOND_FILE)
    chunk = _read(tmp_path)
    assert chunk.later_files and chunk.data == _lines(*ROWS)


def test_idle_seconds_are_since_the_last_change(tmp_path):
    path = _record(tmp_path, _lines(*ROWS))
    os.utime(path, (3_999_999_990.0, 3_999_999_990.0))
    assert _read(tmp_path).idle_seconds == pytest.approx(10.0)


def test_an_unknown_run_and_a_run_without_a_record_are_told_apart(tmp_path):
    (tmp_path / "bare").mkdir()
    with pytest.raises(reader.UnknownRunError):
        _read(tmp_path, run_id="nothing")
    with pytest.raises(reader.UnknownRunError):
        _read(tmp_path, run_id="r" * 1000)
    with pytest.raises(reader.NoRecordError):
        _read(tmp_path, run_id="bare")


@pytest.mark.parametrize("run_id", ["..", ".", "../etc", "a/b", "", "a b"])
def test_a_run_id_that_is_not_a_plain_name_is_refused(tmp_path, run_id):
    with pytest.raises(ValueError):
        _read(tmp_path, run_id=run_id)


def test_a_linked_record_a_linked_run_folder_and_a_pipe_are_refused(tmp_path):
    base = tmp_path / "runs"
    base.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / reader.FIRST_FILE).write_bytes(_lines(*ROWS))
    (base / "linked_folder").symlink_to(outside)
    (base / "linked_file").mkdir()
    (base / "linked_file" / reader.FIRST_FILE).symlink_to(outside / reader.FIRST_FILE)
    (base / "pipe").mkdir()
    os.mkfifo(base / "pipe" / reader.FIRST_FILE)
    for run_id in ("linked_folder", "linked_file", "pipe"):
        with pytest.raises(reader.NotAPlainFileError):
            _read(base, run_id=run_id)


def test_a_runs_folder_that_is_itself_a_link_is_served(tmp_path):
    (tmp_path / "disk").mkdir()
    _record(tmp_path / "disk", _lines(*ROWS))
    (tmp_path / "runs").symlink_to(tmp_path / "disk")
    assert _read(tmp_path / "runs").data == _lines(*ROWS)


@pytest.mark.parametrize("code", [errno.EMFILE, errno.EIO])
def test_a_failure_to_open_that_is_not_absence_is_not_answered_as_an_unknown_run(tmp_path, monkeypatch, code):
    _record(tmp_path, _lines(*ROWS))
    real = os.open

    def failing(path, flags, *args, **kwargs):
        if path == RUN:
            raise OSError(code, os.strerror(code))
        return real(path, flags, *args, **kwargs)

    monkeypatch.setattr(reader.os, "open", failing)
    with pytest.raises(OSError) as raised:
        _read(tmp_path)
    assert raised.value.errno == code
