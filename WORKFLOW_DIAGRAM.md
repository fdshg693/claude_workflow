# claude_workflow ワークフロー図

このファイルは [README.md](README.md) で説明されているワークフローを Mermaid 図で視覚化したものです。

---

## 1. 全体像（鳥瞰図）

`scripts/claude_loop.py` を起点に、YAML で定義された手順を `claude -p /skill_name` の連続呼び出しで自走させる構造です。

```mermaid
flowchart LR
    User([ユーザー]):::user

    subgraph Inputs[入力キュー]
        Issues[ISSUES/<br/>課題キュー<br/>frontmatter: status/assigned]:::input
        Questions[QUESTIONS/<br/>調査依頼キュー]:::input
        Feedbacks[FEEDBACKS/<br/>追加指示]:::input
    end

    subgraph Runner[Python ランナー]
        Loop[scripts/claude_loop.py<br/>YAML を読み step を順次起動]:::core
        Yaml[claude_loop*.yaml<br/>workflow 定義 6 本]:::core
    end

    subgraph CC[Claude Code CLI]
        Skills[.claude/skills/<br/>各ステップ = 1 SKILL]:::skill
        Agents[.claude/agents/<br/>plan_review_agent]:::skill
    end

    subgraph Outputs[成果物]
        Docs["docs/{category}/ver{X.Y}/<br/>PLAN→IMPLEMENT→CHANGES→RETROSPECTIVE"]:::output
        Logs[logs/workflow/<br/>ログ + .costs.json]:::output
        Code[コード変更<br/>自動コミット]:::output
    end

    User -->|ISSUE 起票| Issues
    User -->|フィードバック| Feedbacks
    User -->|起動| Loop

    Loop --> Yaml
    Yaml --> Skills
    Issues --> Skills
    Questions --> Skills
    Feedbacks -.->|--append-system-prompt| Skills
    Skills --> Agents

    Skills --> Docs
    Loop --> Logs
    Skills --> Code

    classDef user fill:#ffe7c2,stroke:#d68000,stroke-width:2px
    classDef input fill:#e1f0ff,stroke:#3a7bd5
    classDef core fill:#fff3b0,stroke:#c79b00,stroke-width:2px
    classDef skill fill:#e8d8ff,stroke:#7c43bd
    classDef output fill:#d3f5d3,stroke:#2e8b57
```

---

## 2. workflow=auto の自動分岐

`--workflow auto`（既定）は `issue_plan` を先行実行し、生成された `ROUGH_PLAN.md` の frontmatter `workflow:` キーで full / quick / research に分岐します。

```mermaid
flowchart TD
    Start([claude_loop.py --workflow auto]):::start
    IP["/issue_plan<br/>課題選定 + ROUGH_PLAN.md 生成"]:::step
    Branch{ROUGH_PLAN.md<br/>frontmatter<br/>workflow:?}:::decision

    Full[full workflow]:::full
    Quick[quick workflow]:::quick
    Research[research workflow]:::research

    Start --> Validate[起動前 validation<br/>4 本の YAML と SKILL.md を検査]:::check
    Validate --> IP
    IP --> Branch
    Branch -->|full| Full
    Branch -->|quick| Quick
    Branch -->|research| Research

    Full --> Done([完了通知<br/>Win トースト + cost 集計]):::done
    Quick --> Done
    Research --> Done

    classDef start fill:#ffe7c2,stroke:#d68000,stroke-width:2px
    classDef step fill:#e8d8ff,stroke:#7c43bd
    classDef decision fill:#ffd6e7,stroke:#c2185b,stroke-width:2px
    classDef full fill:#d3f5d3,stroke:#2e8b57
    classDef quick fill:#fff3b0,stroke:#c79b00
    classDef research fill:#cfe8ff,stroke:#1565c0
    classDef check fill:#f0f0f0,stroke:#666
    classDef done fill:#ffe7c2,stroke:#d68000
```

---

## 3. 3 系統の workflow ステップ列

各 workflow が呼ぶ SKILL の並び。`continue: true` 付きのステップは同一 session ID を `-r` で再開して文脈を引き継ぎます。

```mermaid
flowchart LR
    subgraph FullWF[full — 6 step]
        F1[/issue_plan/] --> F2[/split_plan/] --> F3[/imple_plan/] --> F4["/wrap_up (continue)"] --> F5[/write_current/] --> F6[/retrospective/]
    end

    subgraph QuickWF[quick — 3 step]
        Q1[/issue_plan/] --> Q2["/quick_impl (continue)"] --> Q3["/quick_doc (continue)"]
    end

    subgraph ResearchWF[research — 8 step]
        R1[/issue_plan/] --> R2[/split_plan/] --> R3[/research_context/] --> R4[/experiment_test/] --> R5[/imple_plan/] --> R6["/wrap_up (continue)"] --> R7[/write_current/] --> R8[/retrospective/]
    end

    classDef step fill:#e8d8ff,stroke:#7c43bd
```

補助 workflow:

```mermaid
flowchart LR
    subgraph IPOnly[issue_plan 単発]
        IPo[/issue_plan/]
    end
    subgraph QuestionWF[question — 調査依頼専用]
        QR["/question_research<br/>QUESTIONS/ を消費し報告書で完結"]
    end
    subgraph ScoutWF[scout — ISSUE 発掘]
        SC[/issue_scout/]
    end

    classDef step fill:#e8d8ff,stroke:#7c43bd
```

---

## 4. SKILL 実行時の状態解決とコンテキスト注入

SKILL.md は静的ファイルだが、ロード時に <code>!\`command\`</code> 記法でコマンド出力を埋め込み、毎回 fresh な状態を読み込みます。

```mermaid
flowchart TD
    Trigger[step 実行<br/>claude -p /skill_name]:::trigger
    Load[SKILL.md ロード]:::load

    subgraph Expand[ロード時に展開される情報]
        CC["!cat .claude/CURRENT_CATEGORY<br/>→ app / infra / cicd / util"]:::ctx
        Ver["!bash get_latest_version.sh<br/>→ 最新 ver{X.Y}"]:::ctx
        Date["!date<br/>→ 今日の日付"]:::ctx
        WL["!python *_worklist.py<br/>→ ready な ISSUE / Question 一覧"]:::ctx
    end

    subgraph Inject[--append-system-prompt で重ね注入]
        Note[unattended 注意文]:::inj
        LP[log path]:::inj
        FB[FEEDBACKS/*.md 本文]:::inj
        Rule[AskUserQuestion 禁止<br/>人間依頼は ISSUE 経由]:::inj
    end

    Resolve[パス解決<br/>ISSUES/<cat>/ と docs/<cat>/ver*/ を特定]:::resolve
    Run[SKILL 本体実行]:::run

    Trigger --> Load
    Load --> Expand
    Trigger --> Inject
    Expand --> Resolve
    Resolve --> Run
    Inject --> Run

    classDef trigger fill:#ffe7c2,stroke:#d68000
    classDef load fill:#e8d8ff,stroke:#7c43bd
    classDef ctx fill:#cfe8ff,stroke:#1565c0
    classDef inj fill:#ffd6e7,stroke:#c2185b
    classDef resolve fill:#fff3b0,stroke:#c79b00
    classDef run fill:#d3f5d3,stroke:#2e8b57
```

---

## 5. ISSUE のライフサイクル（frontmatter 状態機械）

ISSUE は `status × assigned` の組合せで状態遷移します。コードを書かず Markdown frontmatter で「次に何をするか」を表現する設計。

```mermaid
stateDiagram-v2
    [*] --> ready_ai: 起票<br/>(scout または手書き)
    ready_ai --> in_progress: issue_plan が選定
    in_progress --> review_ai: 実装完了<br/>wrap_up
    review_ai --> done: retrospective 通過
    review_ai --> need_human_action_human: 人間判断が必要
    need_human_action_human --> ready_ai: ユーザー対応後に戻す
    done --> [*]

    note right of ready_ai
        ready / ai
        = AI が着手して良い
    end note
    note right of need_human_action_human
        need_human_action / human
        = 人間ブロッキング
    end note
```

---

## 6. Deferred command queue（長時間ジョブの外出し）

Claude 自身が「これは時間がかかる」と判断したら、ジョブを Python ランナー側に出して step 完了後に外で実行し、結果を同 session に戻します。

```mermaid
sequenceDiagram
    participant CC as Claude Code (SKILL 実行中)
    participant FS as data/deferred/
    participant Runner as claude_loop.py
    participant Shell as 外部シェル

    CC->>FS: <id>.md に request 書き込み<br/>(長時間 task)
    CC-->>Runner: step 終了
    Runner->>FS: queue を検出
    Runner->>Shell: コマンドを外で実行
    Shell-->>Runner: 標準出力 / 結果
    Runner->>CC: claude -r <session> で resume<br/>結果を文脈に注入
    CC->>CC: 後続処理を継続
```

---

## 7. 成果物の階層と docs ベースの設計レビュー

コードは git でレビューするが、**設計レビューは docs フォルダの履歴を辿る** のがこのワークフローの特徴です。

```mermaid
flowchart TD
    Run[1 回の run]:::run
    Cat[".claude/CURRENT_CATEGORY<br/>= app/infra/cicd/util"]:::ctx
    Dir["docs/{category}/ver{X.Y}/"]:::dir

    P1[ROUGH_PLAN.md<br/>← issue_plan]:::doc
    P2[IMPLEMENT.md<br/>← imple_plan / split_plan]:::doc
    P3[CHANGES.md<br/>← wrap_up / write_current]:::doc
    P4[RETROSPECTIVE.md<br/>← retrospective]:::doc

    Run --> Cat
    Cat --> Dir
    Dir --> P1 --> P2 --> P3 --> P4

    P4 -.->|次の run の参照元<br/>= 設計レビュー| Run

    classDef run fill:#ffe7c2,stroke:#d68000
    classDef ctx fill:#cfe8ff,stroke:#1565c0
    classDef dir fill:#fff3b0,stroke:#c79b00
    classDef doc fill:#d3f5d3,stroke:#2e8b57
```

---

## 凡例

| 図 | 主題 |
|---|---|
| 1 | システム全体の構成要素と関係 |
| 2 | `--workflow auto` の分岐ロジック |
| 3 | 3 系統 + 補助 workflow の step 並び |
| 4 | SKILL ロード時のコンテキスト合成 |
| 5 | ISSUE frontmatter の状態遷移 |
| 6 | deferred queue による長時間ジョブの扱い |
| 7 | docs/ への成果物積層と設計レビュー導線 |
