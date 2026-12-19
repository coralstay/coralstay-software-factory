# coralstay-software-factory

- **소개**: Sigkill Foundry — Claude Code 세션을 태스크 단위로 생성하고 `kill -9`로 회수하는 소프트웨어 공장의 최상위 설계 저장소다. 태스크를 `backlog.md` 계층(마일스톤 · 태스크 · 수용 기준)으로 분해해 역할형 에이전트(Implementer · Reviewer · Verifier · Logger)를 독립 프로세스로 격리 실행하며, 처리량이 아닌 판단의 독립성을 게이트로 삼는다.
- **실측 · 특징**: 스펙 주도 개발(Spec-Driven Development) 5부 설계 문서([design/README.md](design/README.md), 참고 문헌 54건)와 테마 대응 다이어그램 빌드 도구([design/build-diagrams.py](design/build-diagrams.py), `DOT` 8개 · `Mermaid` 1개 → `SVG` 9개)를 관리한다. 실행 코드와 지속적 통합(Continuous Integration) 파이프라인은 3개 하위 컴포넌트 저장소에 분리되어 있으며, 4역할 구조의 효용과 채점 기준은 실측 검증 대상으로 둔다.
- **설치 · CLI**: [design/build-diagrams.py](design/build-diagrams.py)(`build-diagrams --dry-run --json`) · 구현 컴포넌트([agent-orchestrator][ao] · [claude-code-agile-hooks][hooks] · [coding-agent-git-commit-tool][commit])
- **설계 · 운영 문서**: [전체 설계 목차](design/README.md) · [시스템 구성](design/3-아키텍처-설계서/01-시스템-구성.md) · [인터페이스 계약](design/3-아키텍처-설계서/04-인터페이스-계약.md) · [설계 결정 · 권한 경계](design/3-아키텍처-설계서/05-설계-결정.md) · [수용 기준 · 검증 가이드](design/4-구현-계획서/02-수용-기준과-검증.md)
- **실측 · 근거**: [표준 검증 리포트](docs/docsync/VERIFICATION.md) · [참고 문헌 · 원문 대조](design/부록-참고-문헌.md) · [참고 노트](design/참고-노트/README.md)

## 1. 핵심 구조

Reviewer와 Verifier가 Implementer의 추론을 물려받지 않도록 컨텍스트 격리 자체를 게이트로 둔다. 최상위 저장소는 설계 정본과 다이어그램 빌드 도구만 보유하며, 실행 기반 · 규율 · 커밋 포맷 구현은 하위 컴포넌트 저장소로 분리한다.

```mermaid
flowchart LR
    Backlog["backlog.md<br/>마일스톤 · 태스크 · 수용 기준"] --> Orch["agent-orchestrator (Java 25)<br/>독립 프로세스 스폰 · kill -9 회수"]
    Orch --> Impl["Implementer 세션"]
    Orch --> Rev["Reviewer 세션 (컨텍스트 격리)"]
    Orch --> Ver["Verifier · Logger 세션"]
    Impl --> Hooks["claude-code-agile-hooks<br/>규율 · 테스트 게이트"]
    Hooks --> Commit["coding-agent-git-commit-tool<br/>커밋 포맷 · 추적 메타 기록"]
```

| 컴포넌트 | 역할 | 저장소 |
| :--- | :--- | :--- |
| `agent-orchestrator` | Java 가상 머신(JVM) 오케스트레이터 — 역할 에이전트 스폰 · 회수 | [coralstay/agent-orchestrator][ao] |
| `claude-code-agile-hooks` | 규율 레이어 — 훅 · 테스트 게이트 · 상태 전이 | [coralstay/claude-code-agile-hooks][hooks] |
| `coding-agent-git-commit-tool` | 포맷 레이어 — 커밋 메시지 형식만 맞춘다. 토큰 계량은 하지 않는다 | [coralstay/coding-agent-git-commit-tool][commit] |
| 토큰 계량 컴포넌트 (이름 미정) | 계측 레이어 — 토큰 계량. `coding-agent-git-commit-tool`에서 분리 예정 | 미정 |
| `backlog.md` | 태스크 계층 · 상태 저장소 (외부 오픈소스 명령줄 도구) | [MrLesk/Backlog.md][backlog] |

## 2. 저장소 구조

```text
coralstay-software-factory/
├── design/                  # 5부 설계 문서(제안서 · 요구사항 · 아키텍처 · 구현 계획 · 결과 보고서)
│   ├── diagrams/            # Graphviz DOT(8) · Mermaid(1) 원본 및 테마 대응 SVG(9)
│   ├── 참고-노트/           # 외부 문헌 원문 대조 읽기 노트
│   └── build-diagrams.py    # 다이어그램 SVG 렌더 명령줄 도구 (~/githubs/bin/build-diagrams)
├── backlog/                 # backlog.md 마일스톤 · 태스크 · 의사결정 기록
├── components/              # 하위 구현 저장소 마운트(git 제외: agent-orchestrator · agile-hooks · git-commit-tool)
└── docs/docsync/            # docsync 사실 원장(facts.v1.json) · 증거 매니페스트 · 표준 검증 리포트
```

## 3. 빠른 시작

설계 저장소 내부에서는 Python 3 기반 다이어그램 빌드 계획 확인과 문서일치 · 소스 헤더 검증을 바로 실행할 수 있다. 실제 `SVG` 재생성에는 Graphviz(`dot`)와 Mermaid 렌더용 `npx` · 로컬 Chrome이 필요하며, 오케스트레이터 · 훅 · 커밋 도구의 빌드와 테스트는 각 컴포넌트 저장소에서 실행한다.

```bash
# 1. 외부 렌더러 없이 다이어그램 빌드 계획 확인 (JSON 봉투 출력)
python3 design/build-diagrams.py --dry-run --json

# 2. design/diagrams/*.dot · *.mmd 원본을 라이트/다크 대응 SVG로 재생성
python3 design/build-diagrams.py

# 3. 문서일치(docsync) 및 소스 헤더(source-header) 무결성 검증
docsync check --strict .
source-header lint --strict .
```

## 4. 문서 지도

| 구분 · 역할 | 문서 | 설명 |
| :--- | :--- | :--- |
| 전체 문서 목차 (`docs_index`) | [design/README.md](design/README.md) | 5부 설계 문서 전체 목차와 장별 작성 상태 |
| 문서 정보 · 전파 규약 | [design/00-문서-정보.md](design/00-문서-정보.md) | 규범 용어, 요구사항 추적 사슬, 최상위 ↔ 컴포넌트 장 대응표 |
| 제안서 · 원칙 · 범위 | [1.02 원칙](design/1-제안서/02-원칙.md) · [1.03 목표와 범위](design/1-제안서/03-목표와-범위.md) | 불변 원칙(P1~P9), 목표(G-1~G-7), 비목표, 태스크 단위 적용 조건 |
| 이해관계자 · 기능 요구사항 | [2.01 이해관계자와 운영 환경](design/2-요구사항-명세서/01-이해관계자와-운영-환경.md) · [2.03 기능 요구사항](design/2-요구사항-명세서/03-기능-요구사항.md) | 사람 개입 3지점, 역할별 쓰기/읽기 권한, 영역별 요구사항(`ORC` · `RAIL` · `TRL` · `BL`) |
| 아키텍처 (`architecture`) | [3.01 시스템 구성](design/3-아키텍처-설계서/01-시스템-구성.md) · [3.02 동작 명세](design/3-아키텍처-설계서/02-동작-명세.md) · [3.03 컴포넌트 명세](design/3-아키텍처-설계서/03-컴포넌트-명세.md) | 단일 JVM 오케스트레이터 계층, Phase A~C 흐름, 컴포넌트별 명세 |
| 명령줄 · 인터페이스 계약 (`cli_contract`) | [3.04 인터페이스 계약](design/3-아키텍처-설계서/04-인터페이스-계약.md) | 태스크 카드, 커밋 트레일러, `AllocationPolicy`, 쓰기 전 로그(`WAL`) · `runs.jsonl`, 훅 설정 |
| 보안 · 권한 경계 (`security`) | [3.05 설계 결정](design/3-아키텍처-설계서/05-설계-결정.md) | 프로세스 격리(ADR-001), 서명 무결성(ADR-013), 이중 SSH 키 승인 게이트(ADR-022) |
| 검증 가이드 (`cicd`) | [4.02 수용 기준과 검증](design/4-구현-계획서/02-수용-기준과-검증.md) | 결정적 테스트 판정, 테스트 추적 표식, 실측 항목, 반증 기준 |
| 표준 검증 리포트 (`verification`) | [docs/docsync/VERIFICATION.md](docs/docsync/VERIFICATION.md) | `docsync` 기계 실측 요약 및 원장 무결성 리포트 |
| 참고 문헌 (`references`) | [부록 · 참고 문헌](design/부록-참고-문헌.md) · [참고 노트](design/참고-노트/README.md) | 인용 원칙, 54건 학술 · 산업 출처, 원문 대조 기록 |
| 용어집 | [부록 · 용어집](design/부록-용어집.md) | 설계 문서 공통 용어 정의 |

## 5. 적용 경계 및 라이선스

### 적용 경계 및 한계

- **설계 전용 저장소**: 실행 구현과 지속적 통합(Continuous Integration) 파이프라인은 3개 하위 컴포넌트 저장소에 분리되어 있다(`components/`는 `.gitignore` 대상이며 서브모듈이 아니다).
- **비목표 및 적용 조건**: 태스크 내부 처리량 극대화나 완전 자동화를 목표로 삼지 않는다. 단순 스캐폴드 · 단순 생성·조회·수정·삭제(CRUD)처럼 단일 에이전트가 안정적으로 해내는 태스크에는 4역할을 붙이지 않는다([1.03 목표와 범위](design/1-제안서/03-목표와-범위.md)).
- **미결 · 미검증 영역**: Reviewer · Verifier 채점 기준(`TBD(Q-1)`), 커밋 단위 토큰 계량 컴포넌트(`TBD(Q-18)`), 4역할 적용 경계선(`TBD(Q-11)`)은 실측 전 미결 사항으로 유지하며, 5부 구현 결과 보고서([design/README.md](design/README.md))는 구현 실측 전 단계다.

### 라이선스

[GNU AGPL-3.0-only](LICENSE) — 문서와 아티팩트를 포함한 저장소 전체에 적용된다(전문: [LICENSE](LICENSE), [GNU AGPL-3.0 원문][agpl]).

- **상용 라이선스**: 저작권자가 단독이므로 듀얼 라이선스가 가능하다. AGPL 조건(네트워크 서비스 제공 시 수정 소스 공개)이 맞지 않는 상용 사용은 별도 협의한다. 문의: 이 저장소의 GitHub Issue.
- **기여**: 듀얼 라이선스 유지를 위해, 기여자는 자신의 기여를 AGPL-3.0-only와 상용 라이선스 양쪽으로 배포할 권리를 저작권자에게 허여하는 데 동의한 것으로 본다.
- **이전 배포**: 커밋 `a321868` 시점까지의 문서는 MIT로 배포되었고 그 스냅샷은 계속 MIT다.

### English Summary

coralstay-software-factory holds the design of Sigkill Foundry, a software factory that spawns
Claude Code sessions and kills them when their work is done. Software tasks are decomposed into a
`backlog.md` hierarchy (milestone · task · AC) and executed by role-based agents — Implementer,
Reviewer, Verifier, Logger — spawned and reclaimed as independent processes by a JVM orchestrator.
The point is independence of judgment, not throughput: Reviewer and Verifier must not inherit the
Implementer's reasoning, so context isolation itself is used as a gate. This repository contains
the design documents (Korean, under [design/](design/README.md)) and the diagram build CLI
([design/build-diagrams.py](design/build-diagrams.py)); the implementation lives in the component
repositories above. Licensed under [AGPL-3.0-only](LICENSE) ([original text][agpl]); commercial
licensing available on request via a GitHub issue.

<!-- 본문의 모든 외부 링크는 여기서만 정의한다. URL이 바뀌면 이 블록만 고친다. -->

[ao]: https://github.com/coralstay/agent-orchestrator
[hooks]: https://github.com/coralstay/claude-code-agile-hooks
[commit]: https://github.com/coralstay/coding-agent-git-commit-tool
[backlog]: https://github.com/MrLesk/Backlog.md
[agpl]: https://www.gnu.org/licenses/agpl-3.0.html
