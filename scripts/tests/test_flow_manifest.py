"""Tests for flow-manifest.toml (配布マニフェスト) at the repository root."""
from __future__ import annotations

import subprocess
import tomllib
import unittest
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MANIFEST_PATH = REPO_ROOT / "flow-manifest.toml"

# この配下の追跡ファイルは「配布する」か「明示的に除外する」のどちらかに必ず属させる
MUST_CLASSIFY_PREFIXES = ("scripts/", ".claude/")


def _tracked_files() -> list[str]:
    """追跡ファイルと、未追跡だが ignore されていないファイル（コミット前の新規ファイル）。"""
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO_ROOT, capture_output=True, check=True,
    )
    names = [n for n in result.stdout.decode("utf-8").split("\0") if n]
    return [n for n in names if (REPO_ROOT / n).is_file()]


def _matches(spec: str, path: str) -> bool:
    if spec.endswith("/"):
        return path.startswith(spec)
    return path == spec


def _is_safe_relative(spec: str) -> bool:
    p = PurePosixPath(spec)
    return bool(spec) and not p.is_absolute() and ".." not in p.parts and "\\" not in spec


class TestFlowManifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with MANIFEST_PATH.open("rb") as f:
            cls.manifest = tomllib.load(f)
        cls.entries = cls.manifest["files"]
        cls.excludes = cls.manifest["exclude"]["paths"]
        cls.tracked = _tracked_files()

    def _distributed(self) -> dict[str, str]:
        """適用先のパス → core 内のパス。"""
        out: dict[str, str] = {}
        for entry in self.entries:
            src, dest = entry["src"], entry["dest"]
            for path in self.tracked:
                if not _matches(src, path):
                    continue
                if any(_matches(ex, path) for ex in self.excludes):
                    continue
                target = dest + path[len(src):] if src.endswith("/") else dest
                self.assertNotIn(
                    target, out,
                    f"{path} と {out.get(target)} が適用先の同じパス {target} に配置される",
                )
                out[target] = path
        return out

    def test_schema_version(self) -> None:
        self.assertEqual(self.manifest["schema"], 1)

    def test_entries_have_only_known_keys(self) -> None:
        for entry in self.entries:
            self.assertEqual(set(entry), {"src", "dest"}, entry)

    def test_paths_are_safe_relative(self) -> None:
        specs = [e["src"] for e in self.entries] + [e["dest"] for e in self.entries]
        for spec in specs + list(self.excludes):
            self.assertTrue(_is_safe_relative(spec), f"不正なパス: {spec!r}")

    def test_src_and_dest_are_same_kind(self) -> None:
        for entry in self.entries:
            self.assertEqual(
                entry["src"].endswith("/"), entry["dest"].endswith("/"),
                f"src と dest でファイル／ディレクトリの種類が違う: {entry}",
            )

    def test_every_src_matches_a_tracked_file(self) -> None:
        for entry in self.entries:
            self.assertTrue(
                any(_matches(entry["src"], p) for p in self.tracked),
                f"src に該当する追跡ファイルが無い: {entry['src']}",
            )

    def test_every_exclude_matches_a_tracked_file(self) -> None:
        for ex in self.excludes:
            self.assertTrue(
                any(_matches(ex, p) for p in self.tracked),
                f"exclude に該当する追跡ファイルが無い（古い記述）: {ex}",
            )

    def test_destinations_do_not_collide(self) -> None:
        self.assertTrue(self._distributed())

    def test_scripts_and_claude_files_are_all_classified(self) -> None:
        distributed_srcs = set(self._distributed().values())
        unclassified = [
            p for p in self.tracked
            if p.startswith(MUST_CLASSIFY_PREFIXES)
            and p not in distributed_srcs
            and not any(_matches(ex, p) for ex in self.excludes)
        ]
        self.assertEqual(
            unclassified, [],
            "flow-manifest.toml の [[files]] か [exclude] に追加すること",
        )

    def test_manifest_itself_is_not_distributed(self) -> None:
        self.assertNotIn("flow-manifest.toml", self._distributed().values())


if __name__ == "__main__":
    unittest.main()
