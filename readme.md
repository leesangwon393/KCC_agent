# 모아 (MOA) · macOS 파일 정리 에이전트

다운로드한 강의자료와 iPhone·Mac 스크린샷을 읽고 프로젝트 폴더에 정리합니다. Mac 에이전트가 규칙·OCR·로컬 LLM으로 분류하고, 웹 화면에서 보류된 분류를 승인하거나 이동을 되돌릴 수 있습니다.

**결과** · Qwen3-1.7B의 도구 호출 수락률 **76.9% → 99.3%** (수집 평가 27개, 모델 단독, LoRA 684턴 어댑터). 별도 테스트 66개에서 규칙 단독 대비 규칙+LoRA 분류 정확도 **66.7% → 77.3%**를 재현했습니다.

**수상** · 제1회 AI Agent 미니 캡스톤 대회 동상 (2026.11, 팀 수상)  
[실험 결과와 재현 조건](experiments/moa_ablation/results/report.md) · [실험 코드](experiments/moa_ablation/) · [팀 원본 저장소](https://github.com/molba2see/KCC_agent)

## 분류 대기와 자동화 성과

분류 대기 화면에서 파일명, 추천 폴더, 질문, 판단 근거를 검색하고 질문 대기·승인 대기·기타 상태별로 좁힐 수 있습니다. 필터를 바꾸거나 상태가 갱신돼도 선택한 폴더를 기억합니다.

홈의 **자동화 성과**는 기기별 이동 기록에서 처리 방식이 기록된 파일을 한 번씩 집계합니다. 전체 기기를 선택하면 각 기기의 건수를 합쳐 비율을 계산합니다.

- 자동 처리율은 사용자 승인이나 되돌리기 없이 자동 이동한 파일의 비율입니다.
- 사용자 개입률은 직접 승인, 일괄 승인 또는 이동 취소를 경험한 파일의 비율입니다.
- 재분류율은 처음 이동한 프로젝트와 다른 프로젝트로 다시 이동한 파일의 비율입니다.

집계에는 업데이트한 에이전트와 브리지가 필요합니다. 처리 방식이 없는 과거 이동, 실패한 일괄 이동, 대기 중인 미이동 파일은 제외합니다. 브리지는 파일 목록을 자르기 전에 전체 집계값을 받아 전송합니다.

## 실행

**Mac에 연결하려면** 저장소의 `모아 시작.command`를 열어 연결 프로그램을 설치한 뒤, 모아 웹에서 **이 Mac 연결하기**를 선택합니다. 첫 설치에는 인터넷이 필요합니다. 로컬 웹 환경, iCloud 연결 및 설치 범위는 [Mac 설치 안내](web/local/README.md)를 참고하세요.

**개발용 데모 에이전트는** macOS와 Python 3.11 이상에서 저장소 루트 기준으로 실행합니다. 이 명령은 데모 작업 공간을 사용합니다.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r file-lifecycle-agent/requirements.txt
.venv/bin/python file-lifecycle-agent/prototype/demo_v5.py --port 8791
```

[로컬 데모 상태](http://127.0.0.1:8791/api/state) · [웹 UI·Django API·브리지까지 실행](LOCAL_SETUP.md)

## 동작 구조

![Mac 에이전트, 웹, 브리지 구성](file-lifecycle-agent/docs/figures/architecture.png)

## 구성

| 폴더 | 내용 |
|---|---|
| 📂 [`file-lifecycle-agent/`](file-lifecycle-agent/) | 맥에서 도는 에이전트: 파일 판단(Qwen3-1.7B + 규칙), 계획 검증, 승인 실행과 되돌리기 |
| 🌐 [`web/`](web/) | 모아 웹, Django API, EC2 배포 소스 |
| 🔌 [`web/bridge/`](web/bridge/) | 맥 에이전트 상태를 API로 보내고 웹의 명령을 전달하는 브리지 |
| 🖥️ [`web/local/`](web/local/) | Mac 웹앱 설치와 실행 (`모아 시작.command`) |

## 시연

### 1. 아이폰 캡처 → 에이전트가 이름 짓고 폴더에 저장

![demo1](file-lifecycle-agent/docs/figures/demo1_iphone_capture.png)

- **캡처:** 아이폰 뒷면을 두 번 탭하면 단축어가 스크린샷을 iCloud `KCC-inbox`에 저장합니다.
- **가져오기:** 맥의 감시기가 새 파일을 2초 안에 감지합니다. iCloud에 아직 안 내려온 파일은 `brctl download`로 내려받기를 요청합니다.
- **이름 짓기:** macOS Vision OCR로 글자를 읽고, Qwen3-1.7B가 `set_caption` 도구로 짧은 이름을 붙입니다(`Shot_….png` → `KCC 대회 공지.png`). 이름은 화면 속 단어만 쓸 수 있고, 경로 문자와 지시문은 거부합니다.
- **분류:** 내용과 폴더별 `_project.md`를 비교해 맞는 폴더에 자동 저장합니다. 되돌리기도 됩니다.

### 2. eCampus 강의자료 → 한 번 답하면 다음부터 자동

![demo2](file-lifecycle-agent/docs/figures/demo2_lecture_download.png)

- **출처 읽기:** 브라우저가 파일에 남긴 다운로드 페이지 주소(`kMDItemWhereFroms`)로 어느 강의실에서 받았는지 알아냅니다.
- **처음 한 번:** 처음 보는 강의실이면 맥에 **"어느 폴더에 저장할까요?"** 선택 창이 뜹니다.
- **학습:** 고르면 `강의실 → 폴더` 규칙을 저장하고, Qwen이 `update_profile` 도구로 그 폴더 `_project.md`에 메모를 한 줄 덧붙입니다.
- **다음부터:** 같은 강의실에서 받은 파일은 모델 없이 규칙으로 바로 저장합니다. 잘못 저장했으면 되돌리기를 누르면 되고, 그때 배운 규칙도 같이 지워집니다.
- **문서 읽기:** PDF·PPTX·DOCX는 파일 이름과 본문을 읽습니다. 그래서 강의실 주소가 남지 않는 문서 뷰어로 받은 파일도 분류할 수 있습니다.

### 3. 설치 파일 → 3일 뒤 휴지통, 언제든 복구

![demo3](file-lifecycle-agent/docs/figures/demo3_installer_cleanup.png)

- **대상:** 다운로드·바탕화면의 `.dmg`, `.pkg`, 그리고 setup/install이 이름에 들어간 `.zip`·`.exe`입니다. 강의자료는 건드리지 않습니다.
- **기한:** 처음 본 시각부터 N일(기본 3일)이 지나면 `~/.Trash`로 옮깁니다. 지우지 않고 옮기기만 합니다.
- **시연:** 기준이 맥 시계라서, 시계를 3일 앞으로 돌리면 1분 안에 동작합니다.
- **복구:** 웹 화면의 복구 버튼을 누르면 원래 자리로 되돌아갑니다. 모델은 관여하지 않고 정해진 규칙으로만 처리합니다.

### 그 밖의 기능

- **모아서 물어보기:** 5시간마다 맥을 쓰고 있을 때만 확인이 필요한 파일을 번호 목록으로 보여 줍니다. "1,2는 제어공학 폴더 새로 만들어서 넣어"처럼 자연어로 답하면 새 폴더와 에이전트 지침을 만들고 옮깁니다.
- **안전장치:** 모델에는 이동·삭제·셸 도구가 없습니다. 근거는 원문을 그대로 인용해야 하고, 파일 속 지시문은 차단합니다. 모든 이동은 저널에 남고 되돌릴 수 있습니다.

## 웹 실제 데이터 모드

웹은 기본적으로 실제 데이터 모드로 열립니다.

- **로그인하면:** 대시보드, 파일 검색, 폴더, 분류 대기, 보관 대기, Mac 휴지통, 명령 기록이 계정별 에이전트 상태를 사용합니다.
- **명령 전달:** 답변, 이동 승인, 유지, 되돌리기, 휴지통 복구는 브리지 명령 API로 Mac에 전달되고, 상태는 5초마다 갱신됩니다.
- **시연 모드:** 상단의 **시연 모드 보기**를 누르면 브라우저 예시 데이터로 따로 볼 수 있습니다.
- **Mac에서만 바꿀 수 있는 것:** 실제 모드에서는 폴더 설명이 읽기 전용입니다. 지침, 감시, 모델, 정책 변경은 Mac에서 합니다.
- 브리지를 업데이트한 뒤에는 브리지를 다시 실행해야 파일별 프로젝트 정보가 전송됩니다.

## 문서

| 문서 | 내용 |
|---|---|
| [`LOCAL_SETUP.md`](LOCAL_SETUP.md) | Mac에서 클론 후 웹·API·에이전트·브리지 실행 |
| [`file-lifecycle-agent/README.md`](file-lifecycle-agent/README.md) | 에이전트 동작 방식, 실행 옵션, 결과 요약 |
| [`file-lifecycle-agent/docs/local_api.md`](file-lifecycle-agent/docs/local_api.md) | 맥 에이전트의 로컬 HTTP API (웹 연결용 엔드포인트·응답 형식) |
| [`web/INTEGRATION.md`](web/INTEGRATION.md) | 웹과 로컬 실행기 연결 계약 및 미구현 항목 |
| [`file-lifecycle-agent/docs/experiments.md`](file-lifecycle-agent/docs/experiments.md) | 모델·가드·학습 실험 기록 |
