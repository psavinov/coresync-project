"""Minimal source map v3 reader for de-minifying frontend stacks (plans/11 I-12.12).

Only what error tracking needs: decode the VLQ `mappings`, then map a
generated (line, column) to the original (source, line, column, name).
No dependency; maps are produced by `vite build` (`build.sourcemap`).
"""
import bisect
import json
import os
import re
import threading

_B64 = {c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/")}
# Only plain bundle file names are looked up (no paths: never let a client pick a file).
_BUNDLE_NAME = re.compile(r"^[A-Za-z0-9._-]{1,200}\.m?js$")


def _decode_vlq(segment):
    values, value, shift = [], 0, 0
    for char in segment:
        digit = _B64[char]
        value += (digit & 31) << shift
        if digit & 32:
            shift += 5
            continue
        values.append(-(value >> 1) if value & 1 else value >> 1)
        value, shift = 0, 0
    return values


class SourceMap:
    def __init__(self, data):
        self.sources = data.get("sources") or []
        self.names = data.get("names") or []
        root = data.get("sourceRoot") or ""
        if root:
            self.sources = [root.rstrip("/") + "/" + s for s in self.sources]
        # lines[i] = sorted list of (gen_col, src_idx, src_line, src_col, name_idx|None)
        self.lines = []
        src = src_line = src_col = name = 0
        for line in (data.get("mappings") or "").split(";"):
            col, entries = 0, []
            for segment in line.split(","):
                if not segment:
                    continue
                fields = _decode_vlq(segment)
                col += fields[0]
                if len(fields) >= 4:
                    src += fields[1]
                    src_line += fields[2]
                    src_col += fields[3]
                    name_idx = None
                    if len(fields) >= 5:
                        name += fields[4]
                        name_idx = name
                    entries.append((col, src, src_line, src_col, name_idx))
            self.lines.append(entries)
        self._cols = [[e[0] for e in entries] for entries in self.lines]

    @classmethod
    def from_file(cls, path):
        with open(path, encoding="utf-8") as fh:
            return cls(json.load(fh))

    def lookup(self, line, column):
        """1-based line, 0-based column (as in browser stacks, column - 1) -> dict or None."""
        index = line - 1
        if index < 0 or index >= len(self.lines) or not self.lines[index]:
            return None
        pos = bisect.bisect_right(self._cols[index], column) - 1
        if pos < 0:
            return None
        _, src, src_line, src_col, name_idx = self.lines[index][pos]
        return {
            "source": self.sources[src] if 0 <= src < len(self.sources) else None,
            "line": src_line + 1,
            "column": src_col + 1,
            "name": self.names[name_idx] if name_idx is not None and name_idx < len(self.names) else None,
        }


class SourceMapStore:
    """Finds `<bundle>.map` under a directory (e.g. the frontend `build/`), cached per file."""

    def __init__(self, root):
        self.root = os.path.abspath(root) if root else None
        self._cache = {}
        self._index = None
        self._lock = threading.Lock()

    def _find(self, bundle):
        if self._index is None:
            index = {}
            for dirpath, _, files in os.walk(self.root):
                for name in files:
                    if name.endswith(".map"):
                        index.setdefault(name[:-4], os.path.join(dirpath, name))
            self._index = index
        return self._index.get(bundle)

    def get(self, bundle):
        if not self.root or not _BUNDLE_NAME.match(bundle or ""):
            return None
        with self._lock:
            if bundle in self._cache:
                return self._cache[bundle]
            path = self._find(bundle)
            if path is None:
                self._index = None   # a new deploy may have added maps; rescan next time
            try:
                smap = SourceMap.from_file(path) if path else None
            except (OSError, ValueError, KeyError):
                smap = None
            if smap is not None:
                self._cache[bundle] = smap
            return smap
