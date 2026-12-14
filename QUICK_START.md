# QUICK_START

このワークフローを試すには **2 つのパターン** があります。先に自分がどちらに当てはまるか決めてから手順に進んでください。

| パターン | 用途 | カテゴリ追加 | MASTER_PLAN 作成 |
|---|---|---|---|
| **A. このリポジトリをそのまま回す** | ワークフロー自身をワークフローで改善する（再帰的開発を体験する） | 不要（既存 `util` を使う） | 不要（既存 `docs/util/MASTER_PLAN.md` を使う） |
| **B. 自分のプロジェクトに適用する** | 既存／新規プロジェクトの開発駆動に使う | **必要**（`templates` の既定は `app`） | **必要**（`templates` の雛形を書き換える） |

全体像は [README.md](README.md) を、CLI / YAML の詳細仕様は [scripts/README.md](scripts/README.md) と [scripts/USAGE.md](scripts/USAGE.md) を参照してください。

## 共通前提

- **OS**: Linux / WSL / macOS（Windows ネイティブは toast 通知のみ動作確認、本体は POSIX 前提）
- **Python 3.10+**（標準ライブラリ + PyYAML のみ）
- **Claude Code CLI**: `claude` コマンドが PATH 上で解決できること。`claude --version` で確認
- **git**: 自動コミット / セッション再開のために必要

```bash
git clone <this-repo> core    # フォルダ名は任意（スクリプトはフォルダ名に依存しない）
cd core
python -m pip install -r requirements.txt   # PyYAML のみ
cp .claude/settings.json.example .claude/settings.json
```

`.claude/settings.json` の hook は **`AskUserQuestion` 以外を全部 allow** する設定です。`claude -p` で対話入力できない unattended 実行を成立させるために必要なので、社内ポリシー上不可なら `permissions.allow` を明示列挙に書き換えてください。

---

## パターン A: このリポジトリをそのまま回す

このリポジトリは「ワークフロー自身を `util` カテゴリの開発対象として扱う」前提で組まれています。`docs/util/` には `MASTER_PLAN.md` と `ver15.0` 〜 `ver16.9` の履歴がすでに積まれており、`ISSUES/util/` には今後の課題がキューイング済み。

### A-1. カテゴリが `util` になっていることを確認

```bash
cat .claude/CURRENT_CATEGORY    # → util と出れば OK
```

`util` 以外になっていたら戻します:

```bash
echo util > .claude/CURRENT_CATEGORY
```

### A-2. dry-run で構成検査

```bash
python scripts/claude_loop.py --dry-run
```

### A-3. 回す

```bash
# 既定: /issue_plan が ROUGH_PLAN の workflow: frontmatter を書き、それに応じて full/quick/research へ自動分岐
python scripts/claude_loop.py

# 明示指定もできる
python scripts/claude_loop.py --workflow quick
```

成果物は `docs/util/ver{次のバージョン}/` に新しいフォルダができて、`ROUGH_PLAN.md` → `IMPLEMENT.md` → `CHANGES.md` → `RETROSPECTIVE.md` が積まれていきます。これがそのまま「ワークフローでワークフローを改善した記録」です。

---

## パターン B: 自分のプロジェクトに適用する

このリポジトリ単体では適用しません。親リポジトリ `flow`（このリポジトリを `core/`、スターターを `templates/` としてサブモジュールに持つ）の適用ツールを使います。手順は `flow` の `README.md` を参照してください。手動でファイルをコピーする旧手順は廃止しました。

### 何が配られるか

適用先へ配るファイルは [flow-manifest.toml](flow-manifest.toml) に列挙してあります。ファイルの所有者は 3 種類です。

| 所有者 | 対象 | 更新時の扱い |
|---|---|---|
| core 管理 | `flow-manifest.toml` に載るファイル（`scripts/`、`.claude/skills/`・`agents/`・`rules/`・`scripts/`、`ISSUES/README.md`、`scripts/requirements.txt`） | core を更新するたびに上書きされる。適用先で直接書き換えない |
| templates の初期値 | `.claude/CLAUDE.md`、`.claude/CURRENT_CATEGORY`、`.claude/settings.json.example`、`docs/<cat>/MASTER_PLAN.md`、最初の ISSUE など | 初回だけ配置され、以後はプロジェクトのもの |
| プロジェクト所有 | 上記以外すべて | ツールは触らない |

- `requirements.txt` は適用先では `scripts/requirements.txt` に置かれます（適用先自身の `requirements.txt` を上書きしないため）。依存の導入は `python -m pip install -r scripts/requirements.txt`
- `scripts/tests/` は配られません。テストはこのリポジトリで実行します

### 適用後に書き換えるもの

カテゴリ名・`MASTER_PLAN`・最初の ISSUE の書き方は `templates` の `README.md` を参照してください。カテゴリ名は `.claude/CURRENT_CATEGORY` の 1 行で全 SKILL のパス解決が切り替わります（[.claude/skills/meta_judge/WORKFLOW.md](.claude/skills/meta_judge/WORKFLOW.md) §0）。`docs/<cat>/` が無いと起動前 validation で落ちます。

### dry-run → 本実行

```bash
python scripts/claude_loop.py --dry-run
python scripts/claude_loop.py --workflow quick
```

成果物は `docs/<cat>/ver{X.Y}/` に積まれます。

---

## よく使うコマンド（両パターン共通）

```bash
# 既定（auto = ROUGH_PLAN frontmatter で full / quick / research を自動選択）
python scripts/claude_loop.py

# 明示指定
python scripts/claude_loop.py --workflow full
python scripts/claude_loop.py --workflow research

# 特定ステップから（auto 以外）
python scripts/claude_loop.py --workflow full --start 3

# 同じ workflow を 2 周
python scripts/claude_loop.py --max-loops 2

# 事前に未コミット変更を自動コミット
python scripts/claude_loop.py --auto-commit-before

# ISSUE 探索だけ走らせて新規起票（auto には混入しない opt-in）
python scripts/claude_loop.py --workflow scout --category <cat>

# QUESTIONS/ の 1 件を調査して報告書化（実装なし）
python scripts/claude_loop.py --workflow question --category <cat>

# キュー分布の確認
python scripts/issue_status.py
python scripts/issue_worklist.py
```

## 詰まったとき

- **起動前 validation で落ちる** — エラーメッセージにファイル名と該当キーが出る。YAML / SKILL.md の不整合か `.claude/CURRENT_CATEGORY` / `docs/<cat>/` 周りが多い
- **`docs/<category>/ directory does not exist` で落ちる** — パターン B で `.claude/CURRENT_CATEGORY` と `docs/<cat>/` の名前が揃っていない
- **同じエラーがステップを跨いで再発** — `continue: true` のステップでセッション汚染。`--start N` で問題ステップから単独再実行
- **手動再開したい** — ログ末尾の `Last session (full): {uuid}` を控えて `claude -r <uuid>`
- **`.claude/` が編集できない** — CLI `-p` モードの仕様。`python scripts/claude_sync.py export` → `.claude_sync/` で編集 → `python scripts/claude_sync.py import`
- **deferred の `.started` が残った** — orphan として workflow が停止する。`data/deferred/results/<id>.*` を確認 → 副作用を巻き戻し → `.started` を削除して再開

## 次に読むもの

- [.claude/skills/meta_judge/WORKFLOW.md](.claude/skills/meta_judge/WORKFLOW.md) — 3 系統 workflow の選び方と SKILL ランタイム情報共有の設計
- [scripts/USAGE.md](scripts/USAGE.md) — YAML 仕様、継承ルール、ログフォーマット、deferred queue、cost 計測の全部
- [ISSUES/README.md](ISSUES/README.md) — ISSUE のライフサイクル
- [docs/util/MASTER_PLAN.md](docs/util/MASTER_PLAN.md) — MASTER_PLAN を書くときの参考実例
- [.claude/skills/](.claude/skills/) 各 `SKILL.md` — 各ステップが実際に何をするか
