---
id: DRAFT-1
title: design/build-diagrams.py 실행 권한(755)을 git 에 반영한다
status: Draft
assignee: []
created_date: '2026-11-29T08:59:00Z'
labels:
  - chore
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
## 배경
design/build-diagrams.py 는 첫 줄이 `#!/usr/bin/env python3` 인데 git 에는 644 로 기록돼 있다. 작업 트리에서 2026-11-26 16:59 에 755 로 바뀐 채 커밋되지 않았다(내용 변경 없음, 2026-11-29 건강 점검에서 발견). 같은 시각 agile-hooks scripts/work_order.py 도 같은 변경이 있었고 유저 결정으로 755 를 유지해 커밋했다. 유저: "모두 반영", "저장소마다 카드를 한장씩 만드는 규칙을 고정해".

## 범위
실행 권한만 커밋한다. 내용은 바꾸지 않는다.
<!-- SECTION:DESCRIPTION:END -->
