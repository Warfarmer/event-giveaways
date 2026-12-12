# event-giveaways

온라인 경품 이벤트 목록을 모아 마감일 순으로 정리하는 저장소입니다.
GitHub Actions가 매일 오후(KST)에 자동으로 수집·갱신합니다.

## 수집 소스

- 네이버 블로그 `sorrjj` RSS (기억저장소-)
- 오마모 (대한민국 모든 경품이벤트 웹 버전, korissue.mycafe24.com)

## 파일

- `events.json` — 수집된 이벤트 원본 데이터
- `collect.py` — 수집 스크립트 (표준 라이브러리만 사용)
- `.github/workflows/collect.yml` — 매일 18:00 KST 자동 실행

## 주의

- 수집된 정보는 원본과 다를 수 있으니, 참여 전 원본 이벤트 페이지를 확인하세요.
- 개인정보는 이 저장소에 저장하지 않습니다.
