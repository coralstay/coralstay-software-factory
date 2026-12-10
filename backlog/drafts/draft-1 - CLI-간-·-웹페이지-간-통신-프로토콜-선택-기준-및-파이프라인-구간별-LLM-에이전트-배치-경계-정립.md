---
id: DRAFT-1
title: CLI 간 · 웹페이지 간 통신 프로토콜 선택 기준 및 파이프라인 구간별 LLM 에이전트 배치 경계 정립
status: Draft
assignee: []
created_date: '2026-12-10T01:42:00Z'
updated_date: '2026-12-10T02:31:00Z'
labels:
  - architecture
  - protocol
  - agent-harness
  - decision
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
종단간 Agent OS(에이전트 하네스) 파이프라인에서 ① CLI 간 통신 프로토콜 ② CLI·커널 데몬과 웹 대시보드 간 프로토콜 ③ 각 파이프라인 구간별 LLM 에이전트 배치 여부('? 여기에 꽂을까 말까?')를 실측 기준으로 확정하는 아키텍처 결정을 수립한다.

## 1. 왜 필요한가 (Why)
- 16종 자체 CLI(doctree, work-order, agent-orchestrator, source-header, krayctl, central-docs 등)와 웹 대시보드(trace_dashboard, Next.js)가 연결될 때 비정형 문자열 파싱이나 임의 폴링에 의존하면 스키마 불일치·관측 지연·상태 유실이 발생한다.
- 또한 파이프라인 모든 구간에 LLM 에이전트를 심으면 비용·지연·비결정성(환각)이 폭증하고, 반대로 정적 규칙만 두면 비정형 문서·장애 맥락 해석이 막힌다.

## 2. 어떻게 동작하는가 (How · 비교 후보)
- 축 1. CLI ↔ CLI 프로토콜: ① 파일 원장(Markdown·TSV·Git) vs ② stdio JSONL/NDJSON 스트림 vs ③ Unix Domain Socket / JSON-RPC(MCP) / gRPC.
- 축 2. CLI·데몬 ↔ 웹페이지 프로토콜: ① 정적 JSON/SVG 스냅샷 vs ② REST + SSE(단방향 실시간 관측) vs ③ WebSocket / gRPC-Web(양방향 제어 포함).
- 축 3. 파이프라인 구간별 LLM 에이전트 배치 경계:
  - STEP 1(doctree 문헌·도메인 규칙 구조화), STEP 2(태스크 분해·도메인 규칙 정합성 검토·격리 의미 리뷰), STEP 3(krayctl 나노초 병목 로그 → RCA·태스크 환류) 3개 후보 경계에서 무-LLM 베이스라인 대비 LLM 투입 실익을 비교.

## 3. 무엇으로 확인하는가 (Verify)
- 프로토콜: 스키마 검증 실패 검출률, 비정상 종료(SIGKILL) 시 복구 가능성, 이벤트 전달 지연(ms) 및 데몬 상주 비용 실측.
- LLM 배치: 무-LLM 결정론적 규칙 단독 대비 결함 포착 증가분(Recall), 환각·오탐률, 태스크당 비용($1 상한) 대조.

## 4. 적용 경계 및 한계 (Limit)
- 바이트 채점(omnivim), 하드웨어 서명·위상 순서 강제(agile-hooks), 헤더 린트(source-header), 체크섬·구문 컴파일 등 결정론적으로 100% 판정 가능한 하드 게이트에는 LLM을 절대 배치하지 않는다.
- 단일 로컬 작업장 복잡도를 해치는 외부 메시지 브로커 상주는 배제한다.

## 완료 판정 기준 (Acceptance Criteria)
- [ ] #1 CLI ↔ CLI 및 CLI·데몬 ↔ 웹페이지 구간별 후보 프로토콜을 소규모 벤치마크·장애 주입(SIGKILL·연결 단절)으로 비교해 ADR로 확정한다
- [ ] #2 STEP 1~3의 3대 LLM 에이전트 후보 경계별로 '무-LLM 유지 vs 격리 LLM 에이전트 배치' 판정 기준표와 폴백 계약을 SDD 설계서에 반영한다
<!-- SECTION:DESCRIPTION:END -->
