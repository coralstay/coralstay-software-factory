<!-- work-order-hash: e0dfd46d315060b5757259da1de141e678878a1ca0fc96d315ca80bb6f56ac97 -->
# 작업 순서

`work_order.py`가 backlog/tasks의 의존(`dependencies`)으로 만든 파일이다 — 직접 고치지 말고 다시 생성한다. 같은 단계의 태스크는 병렬로, 단계는 위에서 아래로 순차로 진행한다. Done 태스크와 없는 태스크에 대한 의존은 충족된 것으로 본다.

| 단계 | ID | 제목 |
|---|---|---|
| 1 | TASK-21 | agent-orchestrator 서술을 코드에 맞춘다(완료 기록 · 회수 · 배정 조건 · --plain 판독 · 구성 표) |
| 1 | TASK-25 | 주석 4절 적용: design/build-diagrams.py 에 [왜] [동작] [확인] [한계], 실행 권한(755) 반영 |
| 2 | TASK-22 | claude-code-agile-hooks 서술을 코드에 맞춘다(구현 요구사항 범위 · 설정 키 · 검사 시점 · 요구사항 한계) |
