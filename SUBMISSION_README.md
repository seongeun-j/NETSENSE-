# NETSENSE | 과제 10
AI 협업 연구 논문 작성과 가설 검증
정성은 · SKT ALEPH · 2026.12.23

## 먼저 읽을 자료
- 01_Paper/NETSENSE_paper_v1.3.pdf (최종 논문)
- 02_Research_Process/NETSENSE_research_process_v1.0.pdf (연구·AI 협업 과정)
- 02_Research_Process/AI와_나의_판단_3줄.txt
- 08_Reproducibility/NETSENSE_reproducibility_v1.0.pdf (재현 절차)

## 실험 및 결과
03_Raw_Data에는 예비실험(6회)과 본실험(60회)을 구분해 보존했습니다.
04_Experiment는 실제 실험 코드·설정, 05_Analysis는 원본 분석 및 논문 그림 재생성 코드입니다.
06_Results와 07_Figures는 기존 분석 결과·그림을 담고 있으며 08_Reproducibility는 해시·검증·실행 로그입니다.
본실험 원본 파일 63개, 검사 12,117건, 검증 134 PASS, 기술통계 가설 판정 SUPPORTED.
장애 전 이미 DOWN인 원본 2회는 오탐 분석에 포함하고 감지 평균에서 제외합니다.
예비실험은 최종 가설 판정과 합산하지 않습니다.
원본 데이터 분석은 별도 디렉터리에서 재실행하여 결과를 검증하였습니다.
신규 실험 및 의존성 설치는 별도 환경에서 새로 실행하는 절차로 안내합니다.

## 대시보드 (선택 시연)
09_Dashboard에는 연구 진행 과정에서 구축한 Flask 웹 대시보드를 포함했습니다.
ZIP 전체를 압축 해제한 다음 Windows에서 09_Dashboard/run_dashboard.bat를 실행하거나
09_Dashboard/README.md의 실행 절차를 따르면 됩니다.
원본 데이터를 읽기 전용으로 직접 연결하므로 새로운 가상머신 실험을 수행할 필요는 없습니다.
Chart.js 그래프는 CDN을 사용하므로 인터넷 연결이 필요합니다.
Research 메뉴에서 최종 논문, 연구 과정 기록, 재현성 가이드를 열 수 있습니다.
