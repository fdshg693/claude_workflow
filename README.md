# claude_workflow

Claude Code CLI を Python ランナー（`scripts/claude_loop.py`）で順次起動し、
**「課題選定 → 計画 → 実装 → 振り返り」を 1 コマンドで自走させる** ためのワークフローテンプレートです。

このリポジトリは「ワークフロー自身をワークフローで回して改善する」再帰的開発を実践しており、
`docs/util/ver*/` に蓄積された各バージョンの記録がそのまま実例になります。

> 全体の流れを図で把握したい場合は [WORKFLOW_DIAGRAM.md](WORKFLOW_DIAGRAM.md)（Mermaid 図 7 枚）を参照。

## プロジェクトの概要

- **目的**: SKILL（プロンプト）を YAML で並べた手順書を、`claude -p` の連続呼び出しで実行する。Claude Code を「対話する道具」ではなく「ジョブを回す道具」として扱う基盤。
- **コア**: [scripts/claude_loop.py](scripts/claude_loop.py) — YAML を読み、`claude -p /skill_name` を順番に走らせる。ログ、自動コミット、コスト計測、完了通知、フィードバック注入、deferred command queue を内蔵。
- **3 系統のメイン workflow** が `.claude/SKILLS/meta_judge/WORKFLOW.md` に定義されている:
  - `full`（6 step）— `issue_plan → split_plan → imple_plan → wrap_up → write_current → retrospective`
  - `quick`（3 step）— `issue_plan → quick_impl → quick_doc`
  - `research`（8 step）— `full` の前半に `research_context` / `experiment_test` を挟む調査・実験つき
- **自動分岐**: 既定の `--workflow auto` は `/issue_plan` を先行実行し、`ROUGH_PLAN.md` の frontmatter `workflow:` の値で full / quick / research を切り替える。
- **タスクキュー**: 着手対象は `ISSUES/` に Markdown ファイル + frontmatter（`status` / `assigned`）として置く。調査専用の依頼は `QUESTIONS/` で別系統 workflow が回す。
- **バージョン管理**: 各 run の成果物（PLAN / IMPLEMENT / CHANGES / RETROSPECTIVE）は `docs/{category}/ver{X.Y}/` 配下に積み重なる。コードレビューは git だが、**設計レビューは docs フォルダの履歴を辿る**設計。

## フォルダ等の見方

| 場所 | 内容 |
|---|---|
| [WORKFLOW_DIAGRAM.md](WORKFLOW_DIAGRAM.md) | 全体像 / 自動分岐 / step 列 / 状態機械などを Mermaid 図 7 枚で可視化 |
| [scripts/](scripts/) | Python ランナー本体。[scripts/README.md](scripts/README.md) と [scripts/USAGE.md](scripts/USAGE.md) が一次資料 |
| [scripts/claude_loop.yaml](scripts/claude_loop.yaml) ほか | full / quick / research / issue_plan / scout / question の 6 本の workflow 定義 |
| [.claude/SKILLS/](.claude/SKILLS/) | 各ステップで `/skill_name` として呼ばれる SKILL 群。1 SKILL = 1 ディレクトリ + `SKILL.md` |
| [.claude/agents/](.claude/agents/) | Subagent 定義（現状 `plan_review_agent`）。`split_plan` SKILL から呼ばれる |
| [.claude/rules/](.claude/rules/) | SKILL から参照される普遍規約（Python・scripts 編集ルール・`.claude` 編集制約） |
| [.claude/CURRENT_CATEGORY](.claude/CURRENT_CATEGORY) | 現在処理対象のカテゴリ（`app` / `infra` / `cicd` / `util`）。ISSUES と docs のパス解決に使う |
| [ISSUES/](ISSUES/) | 課題キュー。`{category}/{high,medium,low}/*.md`。frontmatter で `ready/ai`、`review/ai`、`need_human_action/human` などを区別。詳細は [ISSUES/README.md](ISSUES/README.md) |
| `QUESTIONS/` | 調査依頼キュー（報告書で完結）。`--workflow question` 専属 |
| [docs/{category}/ver{X.Y}/](docs/util/) | 各 run の成果物。`ROUGH_PLAN.md` → `IMPLEMENT.md` → `CHANGES.md` → `RETROSPECTIVE.md` の順に積層 |
| `FEEDBACKS/` | ユーザーが書いた追加指示。該当ステップ実行時に `--append-system-prompt` で注入され、成功で `FEEDBACKS/done/` に移動 |
| `logs/workflow/` | run ごとのログと `.costs.json` サイドカー（`.gitignore` 済） |
| `data/deferred/` | Deferred command queue。長時間ジョブを step 完了後に外出し実行して同セッションで resume する仕組み |

ファイル単体の役割は [scripts/README.md](scripts/README.md#ファイル一覧) と各 SKILL の `SKILL.md` 冒頭を見るのが速い。

## 有効活用している Claude Code のテクニック

- **SKILL 冒頭の `` !`command` `` 展開でランタイム情報を注入** — SKILL.md の本文に `` !`cat .claude/CURRENT_CATEGORY` `` のように書くと、Claude Code が SKILL ロード時に **コマンドを実行してその標準出力を本文に埋め込む**。これにより SKILL は静的な手順書のまま、起動時の状態（カテゴリ・最新バージョン・今日の日付・現在の ISSUE 一覧）を毎回 fresh に読み込める。実例は [.claude/SKILLS/question_research/SKILL.md:8-13](.claude/SKILLS/question_research/SKILL.md#L8-L13):
  ```
  - カテゴリ: !`cat .claude/CURRENT_CATEGORY 2>/dev/null || echo app`
  - 最新バージョン番号: !`bash .claude/scripts/get_latest_version.sh`
  - 今日の日付: !`date +%Y-%m-%d`
  - AI 向け ready Question: !`python scripts/question_worklist.py --category $(cat .claude/CURRENT_CATEGORY) --format json`
  ```
  **特に [.claude/CURRENT_CATEGORY](.claude/CURRENT_CATEGORY) を介してカテゴリ名が取れること** が肝心で、ほぼ全 SKILL（`issue_plan` / `split_plan` / `imple_plan` / `quick_impl` / `wrap_up` / `write_current` / `retrospective` ほか）はこの仕組みで `ISSUES/<cat>/` と `docs/<cat>/ver*/` の正しいパスを解決している。カテゴリを切り替えるだけで同じ SKILL 群を別プロジェクトに向けられる。
- **SKILL を 1 コマンド = 1 ステップとして扱う** — `claude_loop.yaml` の `steps[]` に `/skill_name` を並べ、シェル側で順次起動する。step 間の文脈引き継ぎは `continue: true`（同一 session ID を `-r` で再開）でフラグ制御。
- **model / effort の step 単位上書き** — `defaults:` で `sonnet / medium` を共通値にし、`issue_plan` だけ `opus / high` といった上書きを YAML で宣言する。`build_command` が `--model` / `--effort` フラグに展開する。
- **`--append-system-prompt` でランタイム指示を注入** — unattended 実行の注意文、現在の log path、`FEEDBACKS/*.md` の本文を CLI 起動時に重ねて注入する。`AskUserQuestion` 禁止と「人間依頼は ISSUE 経由」の規約をプロンプトレベルで強制。
- **Subagent で context isolation** — `split_plan` SKILL は `plan_review_agent` を呼んで計画レビューを別 context に分離する。`Tools: Read, Glob, Grep` だけ与えた読み取り専用エージェント。
- **frontmatter ベースの状態機械** — ISSUE / Question を `status × assigned` の組み合わせで管理し、SKILL 側で遷移条件を持つ。コードを書かずに「次に何をするか」を Markdown で表現。
- **Deferred command queue** — Claude 自身が「これは長時間 task なので外出ししたい」と判定したら `data/deferred/<id>.md` に request を書き、Python ランナーが step 完了後に外で実行 → 結果を `claude -r <session>` で同セッションに戻す。
- **起動前 validation** — `--workflow auto` 時は 4 本の YAML すべてを step 1 実行前に検査し、SKILL.md の存在まで含めて確認する。「validation 通過 = 最後まで到達可能」契約。
- **完了通知 + cost 計測** — Windows トースト（fallback で beep）と `--output-format json` 由来の per-step コスト記録を `logs/workflow/{ts}.costs.json` に出す。長時間 run でも放置できる。
- **`.claude/` 書き込み制約のワークアラウンド** — CLI `-p` モードは `.claude/` を直接編集できないため、[scripts/claude_sync.py](scripts/claude_sync.py) で `.claude_sync/` 経由の export → 編集 → import を回す。
- **Permission を hook で一括許可** — `.claude/settings.json.example` の `PermissionRequest` hook で `AskUserQuestion` 以外を自動 `allow` し、unattended 実行を成立させる。

## 試したい人へ

セットアップ手順と最小 run 例は [QUICK_START.md](QUICK_START.md) を参照してください。
