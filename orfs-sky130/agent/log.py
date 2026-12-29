"""The log of every trial, failures included. One JSON line per trial, only added at the end.

Each line carries the SHA-256 of the line before it. A line that is edited or removed
breaks the chain, and the log then refuses to grow. Only the removal of the very last
lines cannot be seen from the file alone.
"""
import hashlib
import json
import os
from pathlib import Path

from agent.models import Record

START = "0" * 64


class LogError(Exception):
    pass


def digest(line: bytes) -> str:
    return hashlib.sha256(line).hexdigest()


class Log:
    def __init__(self, path: Path):
        self.path = Path(path)

    def _read(self) -> tuple[list[Record], str]:
        raw = self.path.read_bytes() if self.path.exists() else b""
        if raw and not raw.endswith(b"\n"):
            raise LogError(f"{self.path}: the last line is cut")
        records, previous = [], START
        for n, line in enumerate(raw.splitlines(), 1):
            try:
                entry = json.loads(line)
                if entry["previous"] != previous:
                    raise LogError(f"{self.path}, line {n}: the chain is broken, a line was changed or removed")
                records.append(Record.model_validate_json(json.dumps(entry["record"])))
            except (ValueError, KeyError, TypeError) as error:
                raise LogError(f"{self.path}, line {n}: unreadable ({error})") from error
            previous = digest(line)
        return records, previous

    def records(self) -> list[Record]:
        return self._read()[0]

    def add(self, record: Record) -> None:
        _, previous = self._read()
        line = json.dumps({"previous": previous, "record": record.model_dump(mode="json")}, ensure_ascii=False).encode() + b"\n"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "ab") as file:
            file.write(line)
            file.flush()
            os.fsync(file.fileno())
