# QUICK_START

このワークフローを試すには **2 つのパターン** があります。先に自分がどちらに当てはまるか決めてから手順に進んでください。

| パターン | 用途 | カテゴリ追加 | MASTER_PLAN 作成 |
|---|---|---|---|
| **A. このリポジトリをそのまま回す** | ワークフロー自身をワークフローで改善する（再帰的開発を体験する） | 不要（既存 `util` を使う） | 不要（既存 `docs/util/MASTER_PLAN.md` を使う） |
| **B. 自分のプロジェクトに適用する** | 既存／新規プロジェクトの開発駆動に使う | **必要**（`app` / `myapp` 等を新設） | **必要**（`docs/<cat>/MASTER_PLAN.md` をゼロから書く） |

全体像は [README.md](README.md) を、CLI / YAML の詳細仕様は [scripts/README.md](scripts/README.md) と [scripts/USAGE.md](scripts/USAGE.md) を参照してください。

## 共通前提

- **OS**: Linux / WSL / macOS（Windows ネイティブは toast 通知のみ動作確認、本体は POSIX 前提）
- **Python 3.10+**（標準ライブラリ + PyYAML のみ）
- **Claude Code CLI**: `claude` コマンドが PATH 上で解決できること。`claude --version` で確認
- **git**: 自動コミット / セッション再開のために必要

```bash
git clone <this-repo> claude_workflow
cd claude_workflow
python -m pip install -r requirements.txt   # PyYAML のみ
cp .claude/settings.json.example .claude/settings.json
```

`.claude/settings.json` の hook は **`AskUserQuestion` 以外を全部 allow** する設定です。`claude -p` で対話入力できない unattended 実行を成立させるために必要なので、社内ポリシー上不可なら `permissions.allow` を明示列挙に書き換えてください。

---

## パターン A: このリポジトリをそのまま回す

このリポジトリは「ワークフロー自身を `util` カテゴリの開発対象として扱う」前提で組まれています。`docs/util/` には `MASTER_PLAN.md` と `ver15.0` 〜 `ver16.8` の履歴がすでに積まれており、`ISSUES/util/` には今後の課題がキューイング済み。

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

このリポジトリの `.claude/` / `scripts/` / `ISSUES/` / `QUESTIONS/` を **テンプレートとして** 取り込み、新しいカテゴリで自分のプロジェクトを駆動します。

### B-1. ファイル群を対象プロジェクトに配置

新規プロジェクトでも既存プロジェクトでも、以下を持ち込みます:

```
.claude/                  # SKILL 群・settings・rules・CURRENT_CATEGORY
scripts/                  # claude_loop.py 一式
ISSUES/                   # キュー（README.md は必読）
QUESTIONS/                # 調査キュー（任意。使わないなら空でも可）
requirements.txt          # PyYAML 依存
```

`pyproject.toml` は対象プロジェクト側の流儀に合わせてください。

### B-2. カテゴリを新設する

`app` / `infra` / `cicd` / `util` のうちプロジェクトの性格に近いものを採用するか、新しい名前を決めます（例: `myapp`）。

```bash
# 1. CURRENT_CATEGORY を更新
echo myapp > .claude/CURRENT_CATEGORY

# 2. 対応するディレクトリを作る（無いと起動前 validation で落ちる）
mkdir -p docs/myapp
mkdir -p ISSUES/myapp/{high,medium,low}
mkdir -p QUESTIONS/myapp/{high,medium,low}    # question workflow を使うなら
```

カテゴリ名は SKILL 内で `$(cat .claude/CURRENT_CATEGORY)` として全 SKILL が参照しているため、**この 1 行を書き換えるだけで全 SKILL のパス解決が新カテゴリに切り替わります**（README の「Claude Code テクニック」節と [.claude/SKILLS/meta_judge/WORKFLOW.md](.claude/SKILLS/meta_judge/WORKFLOW.md) §0 を参照）。

### B-3. MASTER_PLAN を作る

`docs/<cat>/MASTER_PLAN.md` は **そのカテゴリで何を作っていくかのロードマップ**で、`/issue_plan` SKILL がワークフロー判定の入力として参照します。雛形は既存の [docs/util/MASTER_PLAN.md](docs/util/MASTER_PLAN.md) を見てください。最小構成は次の通り:

```markdown
# myapp MASTER_PLAN

このカテゴリで実現したいゴール・フェーズ分けの記録。

- `./MASTER_PLAN/PHASE1.0.md` — （未着手）プロジェクトのスケルトン構築
- `./MASTER_PLAN/PHASE2.0.md` — （未着手）コア機能の実装
- `./MASTER_PLAN/PHASE3.0.md` — （未着手）...
```

PHASE ファイル本体（`docs/<cat>/MASTER_PLAN/PHASE1.0.md` 等）は **ゴール / 完了条件 / スコープ外** を箇条書きで書きます。これも `docs/util/MASTER_PLAN/PHASE*.md` のどれかを真似るのが速い。

> MASTER_PLAN を書かずに ISSUE だけで回すこともできますが、ワークフローが「全体方針との整合性チェック」を働かせる材料を失うため、最低限の骨組みでも書いておくことを強く推奨します。

### B-4. 最初の ISSUE を 1 件置く

```markdown
---
status: ready
assigned: ai
priority: medium
reviewed_at: "2026-05-14"
---
# プロジェクトのスケルトンを作る

`pyproject.toml` と最低限の src レイアウト・README を整える。
```

frontmatter の意味と取りうる組み合わせは [ISSUES/README.md](ISSUES/README.md) を参照。

### B-5. dry-run → 本実行

```bash
python scripts/claude_loop.py --dry-run
python scripts/claude_loop.py --workflow quick
```

成果物は `docs/myapp/ver{X.Y}/` に積まれます。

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
- **`docs/<category>/ directory does not exist` で落ちる** — パターン B のとき `mkdir -p docs/<cat>` 忘れ
- **同じエラーがステップを跨いで再発** — `continue: true` のステップでセッション汚染。`--start N` で問題ステップから単独再実行
- **手動再開したい** — ログ末尾の `Last session (full): {uuid}` を控えて `claude -r <uuid>`
- **`.claude/` が編集できない** — CLI `-p` モードの仕様。`python scripts/claude_sync.py export` → `.claude_sync/` で編集 → `python scripts/claude_sync.py import`
- **deferred の `.started` が残った** — orphan として workflow が停止する。`data/deferred/results/<id>.*` を確認 → 副作用を巻き戻し → `.started` を削除して再開

## 次に読むもの

- [.claude/SKILLS/meta_judge/WORKFLOW.md](.claude/SKILLS/meta_judge/WORKFLOW.md) — 3 系統 workflow の選び方と SKILL ランタイム情報共有の設計
- [scripts/USAGE.md](scripts/USAGE.md) — YAML 仕様、継承ルール、ログフォーマット、deferred queue、cost 計測の全部
- [ISSUES/README.md](ISSUES/README.md) — ISSUE のライフサイクル
- [docs/util/MASTER_PLAN.md](docs/util/MASTER_PLAN.md) — MASTER_PLAN を書くときの参考実例
- [.claude/SKILLS/](.claude/SKILLS/) 各 `SKILL.md` — 各ステップが実際に何をするか
