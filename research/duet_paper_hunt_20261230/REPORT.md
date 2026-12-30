# EvoNOMOS 논문감 탐색 — 2026-12-30 (Claude)

## 결론 먼저
- 후보 3개의 킬게이트를 모두 실제로 돌렸고, **3개 모두 FALSIFIED**.
- 1순위(K1): 구현 모듈만 바뀐 커밋에서 그 모듈을 직접 import하는 비테스트 모듈이 함께 바뀌는 비율 ρ = **0.192** (56/292 쌍, Wilson 95% [0.151, 0.241], 사건 군집 부트스트랩 [0.137, 0.258]). 문턱 0.5에 못 미침.
- 2순위(K2): 표준 라이브러리 153개 모듈 중 런타임에만 나타나는 모듈이 있는 경우 **4개**(2.6%, Wilson [1.0%, 6.5%]). 정적 폐포는 빠뜨리기보다 부풀린다(중앙값 14.9배).
- 3순위(K3): 정적 폐포 크기와 런타임 적재 크기의 순위 상관 Spearman **0.382** (부트스트랩 [0.234, 0.516]). 문턱 0.8에 못 미침.
- 2026-12-31 범위 축소: 세 시험은 서로 다른 것을 쟀으므로 하나의 결론("정적 import 폐포는 편집 전파·런타임 적재를 대신하지 못한다")으로 묶지 않는다. 각 판정은 자기 범위에서만 유지하며, "살아남은 논문감"이라는 판단은 보류한다. 아래 「반론과 범위 (2026-12-31)」 참조.
- 주장 게이트 변경 없음: C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD.

## Step 1 — 0토큰 지식 순환 엔진
- 실행 위치: `WhoSia/dispatch-hub@78544dd`, 색인 405행 (sha256 `98c47a77…a1ce2ae`).
- `knowledge_query.mjs --lab EvoNOMOS --max-tokens 800`: 일치 40건, 표시 8건 (Stommel 1961, Baggio 2016, Bratthall 2000, BullFrog 2021, Christianson 2023, Borodin 1992, Zimmermann 2005, Krein 2016), `ledger` 0건.
- `knowledge_query.mjs --lab NOMOS --max-tokens 800`: 일치 16건, 표시 7건, `ledger` 0건.
- `data/lab_ledger.jsonl` 6행: EvoNOMOS 주장 0건. 관련 음성 1건만 반영:
  - **LAB-003 (NEGATIVE)**: PageRank 의존 그래프(code_xray)가 변경 파일 찾기에서 단순 grep에 짐 (Recall@5 VANE-Q 0.452 vs 0.759). → "정적 의존 그래프가 실제 변경 위치를 잘 예측한다"는 가설은 이미 불리하다. 그래서 "정적 폐포가 동시 변경을 예측한다"를 새 후보로 세우지 않고, 그 가정에 기댄 **기존 EvoNOMOS 법칙을 깨는 쪽**으로 1순위를 잡았다.
- 주제 질의 4개(`co-change propagation`, `dependency inversion interface`, `import graph static dynamic`, `propagation cost DSM`)에서 기존 학습 노트: MacCormack et al. (2006), Germanos, Azar & Hanna (2023), Zimmermann et al. (2005). 반증 원장 일치 0건.
- 지식 수신함: Research Telegram 「미처리 목록」 비어 있음, 「연결 대기」 보기 2행(NOMOS, MQR) 중 EvoNOMOS 행 없음.

## Step 2 — 논문감 후보 3개

### 후보 1 (1순위) — 실제 이력에서 DIP 부호 반전 문턱의 비용 가정
- 출발점: `tools/empirical_evolvability/interface_coupling_signflip` (2d1f3b3)의 "DIP가 concrete보다 나은 조건 r > 1/(k+1)". 문턱은 "공급자 변경이 그 공급자를 import하는 모든 모듈에 비용을 준다"는 가정에서만 나온다(계약 전체 변경 비용 차이는 1로 상쇄).
- 반증 가능 명제: 인터페이스 모듈을 건드리지 않고 공개 시그니처도 그대로인 구현 모듈 변경에서, 그 모듈을 직접 import하는 비테스트 모듈의 동시 수정률 ρ ≥ 0.5. (편집 비용 문턱은 r* = 1/(1+ρk)이므로 ρ가 작으면 1/(k+1) 문턱은 편집 비용에 대해 성립하지 않는다.)
- 킬게이트: 공개 저장소 5개(httpx, requests, werkzeug, rich, click)의 최근 첫 부모 커밋 최대 1,500개씩을 AST로 훑어 ρ를 잰다. Wilson 하한·부트스트랩 하한 ≥ 0.5면 PASS, 두 상한 < 0.5면 FALSIFIED.
- 가장 위협적인 기존 연구:
  - Zimmermann et al. (2005), *Mining Version Histories to Guide Software Changes* — Drive `1kKedERHSngK7qKCX2MNbZISrCebK38dw`, 학습 노트 STUDIED. 이력의 동시 변경으로 다음 변경을 예측한다.
  - Hassan & Holt (2004), *Predicting Change Propagation in Software Systems* (ICSM 2004) — 웹 검색으로 서지만 확인, 원문 미독, Drive 없음 → 작성 당시(12-30) 미보유 원장 [060]. 아래 "원장 번호" 참고.
  - 차별점: 둘은 동시 변경을 **예측**한다. 이 후보는 동시 변경을 **구조 선택 법칙(문턱)의 반증 자료**로 쓴다.
- 검증 커널: **Python** (CPython `ast`가 기준 파서이고 Go 표준 라이브러리에는 Python 파서가 없다). git 순회만 느리면 그 부분을 Go로 옮길 수 있다.

### 후보 2 — 정적 import 폐포가 런타임 적재를 빠뜨리는가
- 출발점: `runtime_import_closure_signflip` (a1d1777b). 합성 픽스처에서 `importlib` 동적 간선 하나가 문턱을 1/(k+2)에서 1/(k+1)로 옮겼다.
- 반증 가능 명제: 공개 순수 Python 표준 라이브러리 모듈 중 10% 이상에서, 새 인터프리터로 import할 때 정적 AST 폐포에 없는 모듈이 적재된다.
- 킬게이트: 모듈마다 `python3 -I -S` 하위 프로세스에서 `sys.modules` 차이를 재고 정적 폐포와 비교. Wilson 하한 ≥ 0.10 PASS, 상한 < 0.10 FALSIFIED.
- 가장 위협적인 기존 연구 (둘 다 웹 검색으로 서지만 확인, 원문 미독, Drive 없음 → 작성 당시(12-30) 원장 [061], [062]):
  - Salis et al. (2021), *PyCG: Practical Call Graph Generation in Python* (ICSE 2021, arXiv 2103.00587).
  - Åkerblom et al. (2014), *Tracing Dynamic Features in Python Programs*.
  - 차별점: 그들은 호출 그래프와 동적 기능 사용 빈도를 다룬다. 이 후보는 **모듈 단위 import 폐포의 빈틈이 설계 법칙의 문턱을 움직이는지**를 본다.
- 검증 커널: **Python** (실제 CPython import 시스템을 실행해야 한다).

### 후보 3 — 정적 폐포가 모듈 순위만이라도 보존하는가
- 반증 가능 명제: 전파비용 비교에 필요한 것은 상대 순위이므로, 정적 폐포 크기와 런타임 적재 크기의 Spearman ≥ 0.8.
- 킬게이트: K2 행 153개에서 Spearman과 모듈 부트스트랩 5,000회. 하한 ≥ 0.8 PASS, 상한 < 0.8 FALSIFIED. (K2 산출물이 생긴 뒤 봉인했으므로 탐색적 표시.)
- 가장 위협적인 기존 연구 (둘 다 Drive 보유, 학습 노트 STUDIED):
  - MacCormack, Rusnak & Baldwin (2006), *Exploring the Structure of Complex Software Designs* — Drive `1dpToLwPwDdba6PCViESNB_XU3tsd9i93`. 정적 DSM 위의 전파비용.
  - Germanos, Azar & Hanna (2023), *To Change or Not to Change* — Drive `1Fh-B_uaVZKX0CZlXYls34OIN9jkC90a0`. 시간 그래프와 GNN으로 상호작용 모형화.
  - 차별점: 전파비용의 입력 그래프 자체가 런타임 도달과 순위가 맞는지를 잰다.
- 검증 커널: **Python** (통계는 단순해 언어 선택의 영향이 없다).
- 후보 교체 기록: 처음 3순위로 잡은 형식 후보(P42의 "허용 동치 64류 vs 허용+관측 96류" 일반화, Lean)는 claim_gates의 CLASSICAL TIE(Myhill–Nerode) 때문에 논문 신규성 킬이 이미 걸려 있다고 보고, K2 직후 이 측정 후보로 바꿨다.

## Step 3 — 킬게이트 실행 영수증

### K1 — FALSIFIED
- 봉인: 프로토콜 `6e1c87b`, 하네스 `d155d2f` (실행 전 push). 결과 `031997a`, `k1_result.json` sha256 `028e409f7178f27cc4415a70908b255e93821dd169644712c14b2a3fb02824e4`.
- 입력 HEAD: httpx `e347fb5e`, requests `c184a0aa`, werkzeug `8c997aa1`, rich `7d148339`, click `fb0a8e1a`. 커밋 5,838개 중 `.py` 수정 커밋 3,534개 스캔.
- 시드 20261230, 부트스트랩 2,000회, Python 3.13.18, 실행 **795.9 s** (10분 예산 초과, 커밋마다 트리 전체를 다시 읽는 구현 탓).
- 원시 출력 (요약):
```
"verdict_H1_rho_ge_0_5": "FALSIFIED", "events": 118, "pairs": 292, "co_modified_pairs": 56,
"rho": 0.1918, "wilson95": [0.1507, 0.2408], "bootstrap95_event_cluster": [0.1367, 0.2580],
"events_with_any_co_client": 43, "mean_event_fraction": 0.2443,
"control_pairs": 292, "control_co": 34, "control_rate": 0.1164, "control_wilson95": [0.0845, 0.1583],
"test_pairs": 42, "test_co": 3, "test_rate": 0.0714,
"median_clients_k": 2, "r_star_closure_model": 0.3333, "r_star_edit": 0.7228
per_repo events/pairs/co: httpx 109/212/52, requests 0/0/0, werkzeug 3/57/1, rich 6/23/3, click 0/0/0
```
- 위반 건수: 292쌍 중 동시 수정 안 된 쌍 236개, 118사건 중 동시 수정 0인 사건 75개.
- 사후 민감도(탐색적, 판정에 미반영): `__init__.py` 재노출 모듈을 빼도 ρ = 0.189 [0.142, 0.247] (40/212). httpx를 빼면 9사건 4/80.
- 왜 죽었나:
  1. 직접 importer의 동시 수정률은 0.19로, 정적 폐포 비용 모형이 가정한 "전부 함께 비용을 낸다"와 거리가 멀다.
  2. 무관한 비테스트 모듈의 기준선 0.116과 비교해 1.6배에 그친다. import 관계가 실제 편집을 설명하는 몫이 작다.
  3. 그 결과 편집 비용 문턱은 k=2에서 1/(k+1)=0.33이 아니라 0.72로 밀리고, 사건 118개 중 109개가 httpx 한 곳에서 나와 일반화도 어렵다.

### 피벗 → K2 — FALSIFIED
- 봉인: `3a19f98` (프로토콜), `665e572` (하네스). 첫 실행 결과 `8e7e0e8`.
- **하네스 결함 발견과 수정**: 첫 실행의 probe가 기준 시점 전에 `json`을 import해 `re`, `enum` 같은 모듈이 모든 런타임 집합에서 빠졌다(`import json`이 새 모듈 0개로 나옴). K3 입력을 읽다가 찾았다. 수정과 프로토콜 보정문 `06a7991`, 재실행 결과 `7019887`. 첫 실행 파일은 그대로 남겼다.
- 재실행 `k2b_result.json` sha256 `59b0c0773a02a0b6a218b11ad74b295a967309aa04ade70c7a78b134aa11ab3d`, 실행 4.5 s, CPython 3.13.18, stdlib `.py` 트리 sha256 `f41bbe2f…bec1530` (이 빌드의 stdlib 폴더에 배포사 수정 표시 파일이 있다).
- 원시 출력 (재실행):
```
"verdict_H2": "FALSIFIED", "modules": 153, "failed": 1 (genericpath: circular import),
"with_runtime_only": 4, "share": 0.0261, "wilson95": [0.0102, 0.0653],
"median_overapprox_ratio": 14.92, "mean_runtime_only": 0.0458,
top_runtime_only: _sysconfigdata__x86_64-linux-gnu 2, __mp_main__ 1, pyexpat.errors 1, pyexpat.model 1,
                  xml.parsers.expat.errors 1, xml.parsers.expat.model 1
```
- 첫(결함) 실행도 4/153, 같은 판정. 과대 비율 중앙값만 37.3 → 14.92로 바뀌었다.
- 왜 죽었나:
  1. 런타임에만 나타나는 모듈은 153개 중 4개뿐이고, 원인도 이름 문자열 import(`_sysconfigdata`), C 확장의 하위 모듈 등록(pyexpat), multiprocessing 별칭으로 좁다.
  2. 정적 폐포의 문제는 누락이 아니라 과대다. 153개 중 99개가 정확히 372개, 23개가 373개 모듈로 같은 덩어리에 빠진다(함수 안 import까지 따라가면 표준 라이브러리 대부분이 한 강연결 덩어리가 된다).
  3. 합성 실험에서 본 "동적 간선 하나가 문턱을 옮긴다"는 표준 라이브러리 규모에서는 드문 사건이다.

### 피벗 → K3 — FALSIFIED
- 봉인 `98c7c97`. 결함 행 결과 `fd0457e` (Spearman 0.403 [0.272, 0.514]), 수정 행 결과 `7019887`.
- `k3b_result.json` sha256 `9a1e7a7d576d58d42c682840af6cee610810df0b1e2bfe5abcc9bd2e7b92ca71`, 실행 0.83 s, 시드 20261230, 부트스트랩 5,000회.
- 원시 출력 (수정 행):
```
"verdict_H3": "FALSIFIED", "n": 153, "spearman": 0.3819, "bootstrap95": [0.2335, 0.5160],
"kendall_tau_b": 0.2980, "top15_overlap": 0.0667
```
- 왜 죽었나:
  1. 정적 폐포 크기가 372–373에 몰려 순위를 가를 정보가 거의 없다.
  2. 런타임 적재 상위 15개와 정적 상위 15개가 1개만 겹친다(compileall).
  3. 따라서 정적 그래프 위의 전파비용은 크기도 순위도 런타임 도달을 대신하지 못한다(표준 라이브러리, import 시점 한정).

## 다음 피벗 (실행 안 함, 제안)
- ~~살아남은 논문감: 음성 측정 노트~~ → **보류.** 핵심 주장이 Geipel & Schweitzer (2012)와 겹친다(아래 「반론과 범위」). 선행 결과에 없는 차이를 먼저 한 문장으로 세우고 그 차이를 겨냥한 시험을 봉인하기 전에는 쓰지 않는다.
- 가장 싼 다음 킬게이트 하나: 모듈 최상위 import만 쓴 정적 그래프가 순위를 되살리는가(같은 K2 행 재사용, 10분 이내, 새 봉인 필요). 되살리면 "함수 안 import가 포화의 원인"이라는 좁은 결론, 아니면 노트의 주장이 강해진다.
- 반-토끼굴 규칙에 따라 이번 세 미시 사례는 판정 후 닫는다. 실제 규모 C2 구조 개입 시험이 여전히 주 경로다.

## 반론과 범위 (2026-12-31)

판정 숫자(K1 ρ=0.192, K2 4/153, K3 0.382)는 바꾸지 않는다. 바뀌는 것은 거기서 읽을 수 있는 범위다. 아래는 코드·프로토콜·원문을 다시 읽은 것이며 새 실행은 없다.

1. **K1은 폐포가 아니라 직접 import를 쟀다.** 프로토콜의 비용 모형은 *추이적* importer 전체를 말하는데 `k1_comodify.py`의 `importers`는 직접 import 문만 모은다. 따라서 K1은 폐포 전체의 동시 수정률을 말하지 않는다. 간접 importer의 비율은 더 낮을 것으로 **추정**되며(Geipel & Schweitzer는 거리가 멀수록 동시 변경 확률이 줄어드는 것을 보고), 그렇다면 직접 import만 본 것은 H1에 불리한 쪽이 아니다. 측정하지는 않았다.
2. **사건 선택이 좁다.** 인터페이스 모듈과 F의 공개 시그니처가 그대로인 커밋만 셌다. 이는 법칙이 말하는 "공급자 고유의 변경"에 맞춘 조건이라 H1 시험으로는 의도된 것이다. 그러나 전파가 적을 변경을 고른 셈이므로 ρ=0.19를 일반적인 "편집 전파율"로 옮길 수 없다. 조건을 풀었을 때의 ρ는 재지 않았다. 또한 118사건 중 109개가 httpx이고 requests·click은 0개다.
3. **선행 연구.**
   - Geipel & Schweitzer (2012, IEEE TSE 38(6), Drive `1_JqwFqXNKUFaatrvDGk_tkjsPh1RJ88X`, Java): 의존과 동시 변경의 상관은 강하지만 의존의 약 절반은 동시 변경에 한 번도 관여하지 않고, 동시 변경의 대부분은 적은 비율의 의존에 몰린다. 의존만 보는 평가 지표는 믿기 어렵다고 결론 낸다. 간접 의존도 전파에 기여하므로 함께 모형화해야 한다고 본다. → "정적 구조만으로는 부족하다"는 음성 결과는 새롭지 않다. 이 논문은 랩이 P31에서 이미 정독했는데 2026-12-30 탐색에서 빠졌다.
   - Oliva (2016, USP 박사논문, https://teses.usp.br/teses/disponiveis/45/45134/tde-20230727-113255/ , 초록·1장 수준 확인, 전문 미독): A가 B에 의존할 때 B 변경에 A가 함께 바뀌는 비율을 평균 약 32%로 보고하고, 동시 변경의 다수는 의존으로 설명되지 않는다고 한다. 선행 보고는 Oliva & Gerosa (ISSRE 2015). 둘 다 Drive에 없어 미보유 원장 [060], [061]에 올렸다(2026-12-31).
   - 두 연구의 수치는 언어(Java 클래스 대 Python 모듈), 단위, 사건 조건이 달라 ρ=0.19와 직접 비교할 수 없다.
4. **K2·K3은 다른 양이다.** import 시점의 런타임 적재이며 편집 전파가 아니다. 표준 라이브러리 한 빌드에 한정되고 K3은 K2 행을 다시 쓴다.

현재 남는 것: "이 다섯 저장소의 시그니처 불변 구현 변경에서 직접 importer의 동시 수정률은 0.5에 못 미쳤다." 선행 연구와의 차이 후보는 이 조건부(시그니처 불변) 측정을 설계 문턱 r*에 연결한 것 하나이며, 신규성은 확인하지 않았다.

## K1b 간접 import (2026-12-31)

반론 1에서 재지 않았던 값을 쟀다(PROTOCOL_K1B.md를 먼저 커밋, `k1b_result.json`). 같은 118 사건에서 동시 수정률은 직접 56/292 = 0.192(사건 군집 부트스트랩 95% 0.139–0.263), 간접 52/623 = 0.083(0.046–0.129), 폐포 전체 108/915 = 0.118(0.079–0.169)이다. 사전 판정은 ASSUMPTION_SUPPORTED: 간접이 직접보다 낮다.

- 폐포 밖 비테스트 모듈 대조군은 34/324 = 0.105다. 대조군이 있는 httpx에서 간접 0.111, 대조 0.105로 차이가 거의 없다. 간접 import라는 관계만으로 같이 고쳐진다는 증거는 이 자료에 없다(두 비율의 차이 검정은 사전에 정하지 않아 하지 않았다).
- httpx가 212/292 직접 쌍, 324/623 간접 쌍이다. rich의 간접 구간 0.167–0.167은 간접 쌍이 있는 사건 군집이 사실상 하나라는 뜻이라 불확실성으로 읽지 않는다. rich와 werkzeug에는 대조 쌍이 없고, 대조군을 만들 수 없던 사건은 4건이다.
- 도구 오류: 첫 실행은 저장된 K1 결과에 없는 `changed` 필드를 읽어 결과 없이 실패했다. git diff에서 다시 계산하도록 고치고, 직접 쌍과 동시 수정 목록이 K1과 사건별로 같은지 확인한 뒤 다시 돌렸다.
- 바뀌지 않는 것: K1 판정, C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD. 동시 수정은 수정 필요성이 아니다.

## 기록과 범위
- 커밋(전부 `main` 직행, 작성자=커미터 `WhoSia <71053804+WhoSia@users.noreply.github.com>`, AI 트레일러 0개 확인): `6e1c87b`, `d155d2f`, `031997a`, `3a19f98`, `665e572`, `8e7e0e8`, `98c7c97`, `fd0457e`, `06a7991`, `7019887`, 그리고 이 보고서 커밋.
- 건드리지 않은 경로: Go 이관 파일, `lawkit/`, `receipts`, `tools/`. 사용자 지시대로 새 폴더 `research/duet_paper_hunt_20261230/`에만 썼다. (AGENTS.md의 "새 실험은 `tools/empirical_evolvability/` 아래" 규칙보다 이번 지시를 따랐다.)
- 미보유 문헌: 00_MISSING_LITERATURE에 [060] Hassan & Holt 2004, [061] Salis et al. 2021, [062] Åkerblom et al. 2014 추가, 헤더 59 → 62건, 번호 연속·링크 3개 되읽기 확인.
- 원장 번호(2026-12-31 되읽기): 위 [060]–[062] 세 항목은 현재 원장에 없다. 현재 [060], [061]은 Oliva 두 문헌이며 전체는 61건이다.
- 학습 노트: 이번에 정독한 논문 없음 → 새 노트 없음. 전보: 다른 랩의 다음 단계를 바꾸는 결과 없음 → 발송 없음. 「연결 대기」 표시 대상 노트 없음. Notion 현재 항목과 GPT 토론장은 이번 지시 범위(격리) 때문에 고치지 않았다.
- 한계: 저장소 5개는 연구자가 골랐다(표본 아님). 동시 수정은 "바뀐 파일" 결과이지 "바꿔야 했던 파일" 결과가 아니다. 쌍은 사건 안에서 독립이 아니다(그래서 사건 군집 부트스트랩을 함께 냈다). K2/K3는 import 시점만 본다. 인간 판정·노동 시간 없음.
