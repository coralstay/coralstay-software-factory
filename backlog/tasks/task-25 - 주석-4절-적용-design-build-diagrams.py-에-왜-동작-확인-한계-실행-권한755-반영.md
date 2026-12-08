---
id: TASK-25
title: '주석 4절 적용: design/build-diagrams.py 에 [왜] [동작] [확인] [한계], 실행 권한(755) 반영'
status: In Progress
assignee: []
created_date: '2026-12-04T06:38:00Z'
updated_date: '2026-12-08T09:15:00Z'
labels:
  - docs
  - format
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
## 배경
유저(2026-11-30 · 12-04): 모든 소스 · 테스트 파일에 네 가지(왜 · 동작 · 확인 · 한계)를 주석으로, 저장소마다 카드 한 장. 규칙: source-header decision-1 · TASK-44. 단계 B 의 마지막 저장소.
2026-12-04 이 저장소 source-header lint: Q001 1(design/build-diagrams.py).
같은 파일의 실행 권한 변경(644 → 755, 작업 트리에 커밋 안 된 채 있음)은 DRAFT-1 의 일이었는데, 유저 결정(2026-12-04 '4절 카드에 합치기')으로 이 카드가 맡고 DRAFT-1 은 보관한다.

## 비즈니스 규칙
- B1 (AC #1) 4절은 근거가 있는 사실만
- B2 (AC #2) 주석 · 실행 권한만 바꾼다 — 코드 줄은 그대로이고 빌드 결과(SVG)가 같다

## 하지 않는 것
동작 변경, 다른 저장소의 비슷한 스크립트
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 design/build-diagrams.py 가 헤더 바로 아래 4절을 갖고 실행 권한이 755 로 커밋되며 'source-header lint --strict' 가 exit 0 이다(B1)
- [ ] #2 주석 · 권한만 바뀌었다: ast.dump 동일, 임시 복제본에서 빌드한 SVG 가 저장소의 SVG 와 같다(B2)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 lint --strict · ast 비교 · 빌드 결과 비교 출력을 Notes 에 첨부하고 DRAFT-1 을 보관한다
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
### Subjective
유저: 모든 파일에 왜 · 동작 · 확인 · 한계 주석, 저장소마다 카드 한 장. 실행 권한 변경(DRAFT-1)은 이 카드에 합친다(2026-12-04).

### Objective
- lint Q001 1(design/build-diagrams.py). testCommand 없음
- 작업 트리에 build-diagrams.py 권한 644 → 755(2026-11-26 16:59, 내용 변경 없음)
- 2026-11-29 건강 점검: 임시 복제본에서 빌드해 SVG 9개가 저장소와 같게 다시 만들어짐

### Assessment
4절과 권한을 한 커밋에 넣고, 빌드 결과가 같은지 다시 확인한다.

### Plan
1. 4절 작성 → lint · ast · 임시 복제본 빌드 비교 → 커밋(권한 포함) → DRAFT-1 보관 → Notes → Done → PR.
<!-- SECTION:PLAN:END -->
