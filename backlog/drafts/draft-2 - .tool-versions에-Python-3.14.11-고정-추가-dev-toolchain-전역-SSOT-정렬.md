---
id: DRAFT-2
title: .tool-versions에 Python 3.14.11 고정 추가 (dev-toolchain 전역 SSOT 정렬)
status: Draft
assignee: []
created_date: '2026-12-11T06:38:00Z'
labels:
  - runtime
  - python
  - dev-toolchain
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
## 배경 (Why)
2026-12-11 유저 확정으로 dev-toolchain/.tool-versions(전역 SSOT) 및 antigravity 담당 Python 저장소 16곳을 python 3.14.11로 일괄 고정했다. 이 저장소는 design/build-diagrams.py 등 Python 스크립트를 포함하지만 루트 .tool-versions에 python 3.14.11 핀이 없어 전역 상속에만 의존한다.

## 제안 동작 (How)
- 루트 .tool-versions에 python 3.14.11 행을 추가해 전역 SSOT와 명시적으로 고정한다(decision-26의 시스템 Python 3.9 표준 라이브러리 호환 하한 유지).

## 완료 판정 기준 (Verify · Acceptance Criteria)
- [ ] #1 .tool-versions에 python 3.14.11이 기록되고 dev-toolchain status에서 불일치 0건이 확인된다
- [ ] #2 python 3.14.11 환경에서 design/build-diagrams.py 및 기존 검증이 통과한다

## 적용 경계 및 한계 (Limit)
- 타 에이전트 담당 저장소 규약(decision-25)에 따라 antigravity는 초안 1장만 작성하고 코드·설정은 손대지 않음 — 담당 claude 에이전트가 검토·승격 후 반영
<!-- SECTION:DESCRIPTION:END -->
