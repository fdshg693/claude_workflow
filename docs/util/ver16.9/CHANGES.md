---
workflow: manual
source: flow/plans/core-versioning-and-lab
---

# ver16.9 CHANGES

前バージョン ver16.8 からの変更差分。ワークフロー（`claude_loop.py`）を回さず手動で積んだ版で、`ROUGH_PLAN.md` / `IMPLEMENT.md` は無い。計画は親リポジトリ `flow` の `plans/core-versioning-and-lab/02-core-release.md`。

この版から、core の版は git タグ `v{X.Y}` で識別する（`docs/util/ver{X.Y}` の最新と一致させる）。`v16.8` は差分の基準点として `INIT` コミットに打ってあり、配布マニフェストを持たない。

## 変更ファイル一覧

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `.claude/SKILLS/` → `.claude/skills/` | 移動（rename） | ディレクトリ名を小文字に変更し、参照パスを更新（`docs/util/ver*/` の履歴は除く） |
| `scripts/*.py`、`scripts/claude_loop_lib/*.py`、`scripts/tests/*.py` | 変更 | `claude_workflow.scripts.` で始まる絶対 import を、`scripts/` 起点の import に統一 |
| `flow-manifest.toml` | 新規 | 配布マニフェスト。適用先へ配るファイルの「core 内のパス → 適用先のパス」と除外パス |
| `scripts/tests/test_flow_manifest.py` | 新規 | 配布マニフェストの整合検査（9 case） |
| `QUICK_START.md` | 変更 | パターン B の手動コピー手順を廃止し、親リポジトリ `flow` の適用ツールへの案内と、ファイルの所有者 3 種類の説明に置き換え |
| `.claude/rules/scripts.md` | 変更 | §6（配布マニフェストと版）を追加 |
| `scripts/README.md` | 変更 | 「テスト」節に `test_flow_manifest.py` の説明を追記 |
| `docs/util/ver16.9/CHANGES.md` | 新規 | 本ファイル |

## 変更内容の詳細

### import をフォルダ名に依存しない形に統一

`scripts/` 配下の 26 ファイル・60 行が `from claude_workflow.scripts.claude_loop_lib.… import` の形で import していた。これはリポジトリのフォルダ名が `claude_workflow` で、かつその親ディレクトリが `sys.path` にあるときしか解決できず、`python scripts/claude_loop.py --dry-run` は `ModuleNotFoundError: No module named 'claude_workflow'` で落ちていた。適用先プロジェクトには `scripts/` だけが配られ `claude_workflow` というパッケージは存在しないので、適用先でも動かない。

`claude_workflow.scripts.` の接頭辞を外し、`from claude_loop_lib.workflow import …` / `import claude_loop` の形に揃えた。`python scripts/xxx.py` は `scripts/` を `sys.path` の先頭に入れ、テストは `scripts/tests/_bootstrap.py` が同じことをするので、追加の設定なしで解決できる。

テストは、フォルダ名を `claude_workflow` に見せかけて実行しても 325 件中 41 件が失敗していた。原因は同じモジュールが `claude_workflow.scripts.issue_worklist` と `issue_worklist` の 2 つの名前で別々に読み込まれ、`sys.modules["issue_worklist"]` の参照や `patch` の対象が実体とずれていたことで、import の統一だけで 325 件すべてが通るようになった（環境依存の失敗は残っていない）。

### 配布マニフェスト `flow-manifest.toml`

適用先へ配るファイルを TOML で列挙する。読むのは親リポジトリの適用ツール（標準ライブラリの `tomllib` で読める）。

- `[[files]]`: `src`（core 内のパス）と `dest`（適用先のパス）の組。`/` で終わるパスはそのディレクトリ配下の追跡ファイルすべて、それ以外はファイル 1 つ。グロブは使わない
- `[exclude].paths`: 配布しないパス。`[[files]]` のディレクトリ指定より優先する
- 配布するもの: `scripts/`（`scripts/tests/` を除く）、`.claude/skills/`、`.claude/agents/`、`.claude/rules/`、`.claude/scripts/`、`ISSUES/README.md`、`requirements.txt`
- `requirements.txt` は適用先では `scripts/requirements.txt` に置く（適用先自身の `requirements.txt` を上書きしないため）
- 配布しないもの: `scripts/tests/`（適用先のテスト探索に混ぜない）、`.claude/CLAUDE.md`・`.claude/CURRENT_CATEGORY`・`.claude/settings.json.example`（templates が初期値を持つ）、`.claude/claude_docs/`（core 自身の開発用）。`[[files]]` に載らない `docs/`・`ISSUES/util/`・`QUESTIONS/` なども配布されない

### `test_flow_manifest.py`

マニフェストに載っていない新規ファイルは配布されず気づきにくいので、テストで検出する。

- `src` と `exclude` のすべてに、該当する追跡ファイルが存在する（古い記述が残らない）
- `scripts/` と `.claude/` 配下の追跡ファイル（コミット前の未追跡ファイルを含む）は、配布対象か `exclude` のどちらかに必ず属する
- 適用先で 2 つのファイルが同じパスに配置されない
- パスは相対で `..` を含まず、`src` と `dest` の種類（ファイル／ディレクトリ）が揃っている

## テスト

`python -m unittest discover -s scripts/tests -t .` で 334 件 PASS（既存 325 + 新規 9）。`python scripts/claude_loop.py --dry-run` は exit 0。

## ISSUE 状態変化（ver16.8 → ver16.9）

変化なし。
