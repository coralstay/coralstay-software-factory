---
id: DRAFT-2
title: '주석 4절 적용: design/build-diagrams.py 에 [왜] [동작] [확인] [한계], 실행 권한(755) 반영'
status: Draft
assignee: []
created_date: '2026-12-04T06:38:00Z'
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
