# NETSENSE | Research Dashboard

최종 논문과 동일한 원자료 및 검증 결과를 사용하는 Flask 시연 웹입니다.
Windows Python 3.12 환경을 권장합니다. ZIP 전체를 새 폴더에 압축 해제합니다.

## 실행 (Windows)
- 최초 실행: `run_dashboard.bat` 더블 클릭. 새 가상환경을 만들고 의존성을 설치합니다.
- 또는 PowerShell에서 이 폴더로 이동한 후 아래 명령을 순서대로 실행합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

브라우저 주소창에 http://127.0.0.1:5050 입력. 서버 종료는 실행 창에서 Ctrl+C.
기존 NETSENSE 대시보드가 실행 중이면 먼저 종료합니다(포트 5050 충돌 방지).
Python 의존성 설치 및 Chart.js CDN 그래프 로딩에는 인터넷 연결이 필요합니다.
설치 이후에는 마지막 실행 명령만 수행해도 됩니다.

## 화면 및 데이터
- Overview: 요약 지표, 가설 판정 및 조건별 그래프
- Policy Analysis: 정책별 오탐·감지 시간 및 실패율
- Trial Explorer: 회차별 기록과 조건 필터
- Event Timeline: 헬스체크 시퀀스 및 상태 전이
- Health Logs: 전체 체크 로그 조회
- Data Integrity: 원본 해시, 검증 보고서 비교
- Research: 실험 설계, 참고문헌 및 최종 연구 산출물 PDF 연결

기본 데이터는 본실험이며 예비실험도 선택 가능합니다.
데이터는 상위 `03_Raw_Data`, 검증 및 가설 판정 파일은 상위 `06_Results`에서 읽습니다.
폴더 구조를 유지해야 하며 본실험 원자료를 수정하지 않습니다.
별도의 VM, DB, 비밀번호는 필요하지 않습니다. 서버는 루프백(127.0.0.1)에만 바인딩합니다.
본 대시보드는 저장된 실험을 탐색하는 도구이며 실시간 네트워크 모니터링 서비스는 아닙니다.

## 제출본 변경점
원래 사용자 대시보드의 화면과 분석 로직을 유지하였습니다.
최종 ZIP 폴더 경로 연결, 본실험 기본 선택, 연구 PDF 링크, 실행·검증 안내를 추가하고 백업 파일 두 개는 제외하였습니다.

## 검증
```powershell
.\.venv\Scripts\python.exe verify_dashboard.py
```
Flask 테스트 클라이언트로 페이지, API, 원본 일치 여부 및 문서 열기 응답을 검사합니다.

제출 패키지 제작 환경에서는 Flask 설치가 제한되어 Python/JavaScript 구문 및 원자료 계산 함수만 검사했습니다. 실제 HTTP·브라우저 실행 검증은 로컬의 위 명령으로 수행합니다.
