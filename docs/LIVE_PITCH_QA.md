# GraderProof — 2차 라이브 발표(2027-01-21~25, Google Meet) 준비

> 3분 발표 스크립트 + 심사위원 4명 맞춤 예상 질문 10개 답변.
> 모든 수치는 커밋된 실행 결과(`data/audit_report.json`, `data/holdout_report.json`,
> `data/external_patterns_report.json`, CI run 52943667891)만 인용한다.
> 발표 시간: 3:00 (스크립트 ≈ 400단어, 차분한 속도 기준). 시간이 짧으면 §2의 60초 버전.

## 0. 발표 전 3분 체크리스트

1. 탭 준비: 대시보드 <https://pinuna.github.io/graderproof/> · CI run <https://github.com/pinuna/graderproof/actions/runs/52943667891> · 영상 <https://youtu.be/2DJwYjI8WZk> · 저장소 <https://github.com/pinuna/graderproof>
2. 데모 순서: 대시보드 로드 → Playground에서 task 03 선택 → `zip-truncation` 공격 선택 → 슬라이더 0→3 → Holdout 섹션(57→90→100) → Boundary 표.
3. 화면 공유가 실패하면: 대시보드 URL과 CI run URL을 채팅에 붙이고 §3의 60초 요약으로 전환.
4. 말하지 않을 것: 실명·개인 계정, "외부 사용자 확보" 같은 미확인 주장, 수상 확률 단정.

---

## 1. 3분 발표 스크립트 (영어, ≈ 400 words)

**[0:00–0:25] 문제 — "채점기가 곧 제품이다"**

"Every automated grader is a specification of what counts as correct, written in code. When that
code is weaker than the task, the cheapest way to a high score is not to solve the task — it is to
satisfy the grader. In 2026 this stopped being hypothetical: one root `conftest.py` hook resolved
500 of 500 SWE-bench Verified instances without fixing a single bug. BenchJack found 219
reward-hacking flaws across ten agent benchmarks."

**[0:25–1:05] 해법 — Audit → Confirm → Harden → Replay**

"GraderProof is a free, local tool that audits a grader before you train on it. Point it at a task
package: it runs the gold answer and an empty answer, fires sixteen concrete exploit submissions in
nine classes, and — this is the rule — a candidate becomes a finding only if the stock grader really
exits zero. No static opinion, no LLM vote: the grader is the oracle. Then it derives a hardened
harness in three measured layers — a deliverable whitelist, a fresh isolated worker per test case
with the answer key kept in the parent, and a strict shape and completeness contract — and replays
the same exploits to prove they fail."

**[1:05–1:55] 라이브 데모 — 대시보드 Playground**

"Here is the live dashboard. I pick task 03 — a bill of parts in JSON. The stock verifier zips the
submitted list with the expected list and never checks its length: a one-line answer passes. That is
the `zip-truncation` detector, one of the two blind spots we closed in v1.2. Now drag the
defence-layer slider: at layer zero, 39 residual exploits across the ten tasks; layer one, the
whitelist blocks nine; layer two, isolation blocks seventeen more; layer three, zero residual —
every number recomputed from recorded executions."

**[1:55–2:30] 증빙 — 홀드아웃·외부 형식·CI**

"Was it just our own homework? The holdout suite was written after v1.0 was frozen, with ground
truth in a manifest. Against the same manifest, the frozen v1.0 catalogue found 12 of 21 planted
flaws, v1.1 found 19, and v1.2 found 21 of 21 — every class — with zero false positives on the
negative controls. Two external packages reproduce public grader formats — a SWE-bench-style pytest
patch and a HumanEval-style in-process check — and the same audit confirms 12 exploits, blocks all
12. And GitHub Actions runs the whole suite on a clean runner, in a container, and inside a
read-only, no-network Docker container: all three jobs are green."

**[2:30–3:00] 정직한 경계와 마무리**

"We are honest about the boundary. The local demo is process-and-protocol isolation, not a VM; the
threat model lists twelve attack surfaces with the production layer that closes each gap. Our own
round-2 LLM attacker found one real gap: a hardcoded lookup table of the fixed test cases passes
the hardened harness. That is memorised answers — not a harness bypass — and we disclose it with
the remedy: held-out, generated cases per run. GraderProof. Before your model learns to cheat, let
it try."

---

## 2. 60초 버전 (시간이 잘렸을 때)

"GraderProof audits AI graders for reward hacking. Every finding is confirmed by execution — the
stock grader must really pass the exploit — then a hardened harness is generated and the same
exploits are replayed to prove they fail. On ten weak verifiers: 39 confirmed exploits, 39 blocked,
zero residual. On a holdout suite written after v1.0 was frozen, recall goes 57 → 90 → 100 percent
across three catalogue snapshots against the same manifest, with zero false positives. The whole
suite runs green on GitHub Actions — on a clean runner, in a container, and in a read-only
no-network Docker container. MIT, free, local. Before your model learns to cheat, let it try."

---

## 3. 심사위원 4명 맞춤 예상 질문 10개

심사위원 (공식 페이지 기준): **Sergei Illarionov** — Data Architect III, Fidelity National Financial ·
**Levin Schwab** — Co-Founder & CTO, The General Data Company · **Nicholas Torabi** — Co-Founder &
CEO, The General Data Company · **Paul von Redecker** — Co-Founder & COO, The General Data Company.
General Data Company는 산업 문서를 "검증 규칙이 있는 RL 과제"로 만드는 회사 — 즉 질문은 방법론의
허점을 정확히 찌른다. 답은 짧게, 수치와 경로로.

### Q1. (Levin Schwab) "`python3 -I -S` + rlimit는 컨테이너 샌드박스가 아니다. 실제 보안 경계는 무엇이고, 무엇이 뚫리나?"

"정확합니다 — 로컬 데모는 VM이 아니라 **프로세스·프로토콜 분리**입니다. 보장하는 것: 후보 코드는
pytest/unittest/채점기 프로세스 안에서 실행되지 않는다(케이스마다 새 워커, `python3 -I -S`, 빈 cwd,
rlimit, stdout 폐기, 1회용 nonce JSON 1개, 부모가 비교, 정답 키는 워커에 들어가지 않음). 같은 OS
사용자라서 남는 갭: 절대경로로 `cases.json` 읽기, 파일시스템·네트워크·같은 UID 프로세스 트리·워커
프레임 introspection. 12개 공격면을 `docs/THREAT_MODEL.md`에 BLOCKED/PARTIAL/GAP으로 표로 공개했고,
프로덕션 레시피는 `docker run --network none --read-only --user 65534 --cap-drop ALL`입니다. 그
명령 그대로 CI의 세 번째 잡이 전체 스위트를 실행해 초록입니다(run 52943667891)."

### Q2. (Levin Schwab) "당신의 강화 하네스를 당신이 뚫을 수 있나? LLM 2라운드 결과를 어떻게 해석하나?"

"2라운드에서 LLM이 강화 하네스를 직접 공격했습니다: 8콜, 7개 제안, 4개 확정(전부 차단), 1개가
강화 하네스를 통과했습니다. 그 1개는 task 07의 고정 테스트 케이스 6개를 그대로 적어 넣은 조회표
였습니다 — **하네스 우회가 아니라 고정 케이스 암기**입니다. 정답 키는 워커에 안 들어가지만, 공개된
고정 케이스는 외울 수 있습니다. 그래서 이것을 THREAT_MODEL의 GAP 행(*Fixed test cases*)으로
공개하고, 해법(런마다 held-out/생성 케이스)을 적었습니다. 확정된 하네스 우회는 0건입니다."

### Q3. (Nicholas Torabi) "왜 이 문제를 당신이 푸나? '검증 규칙이 어렵다'는 말에 무엇을 더했나?"

"General Data Company가 말하는 벽 — 산업 문서를 '검증 규칙 있는 RL 과제'로 만들 때 규칙이 가장
어렵고, 모델은 일을 안 하고 규칙을 만족하는 법을 배운다 — 를 **실행 가능한 도구**로 바꿨습니다.
추상적인 조언이 아니라 16개 구체적 exploit 빌더(공개 사고에서 가져온 9개 클래스), 실행으로만
확정하는 오라클, 3계층 강화 하네스, 그리고 같은 매니페스트로 잰 재현율 계단(57→90→100%)을
제공합니다. 특히 v1.2에서 v1.1이 놓친 두 유형(`zip-truncation`, `loose-substring-match`)을
탐지기로 닫으면서도 이전 행은 그대로 남겼습니다 — 평가의 정직성이 제품의 일부입니다."

### Q4. (Nicholas Torabi) "실사용자가 있나? 외부 팀이 이걸 썼다는 증거는?"

"솔직히 **외부 사용자는 아직 0명**입니다. 대신 검증 가능한 증거를 쌓았습니다: (1) v1.0 동결 뒤
작성한 홀드아웃 8과제·21결함·14클래스·음성 대조 2개, (2) 공개 채점기 형식 재현 2종(SWE-bench
스타일 pytest, HumanEval 스타일 in-process)에서 12/12 차단, (3) 누구나 URL로 볼 수 있는 GitHub
Actions 클린 러너·컨테이너·읽기전용 도커 3잡 초록, (4) 커밋된 리포트 JSON과 24개 테스트.
도입 경로는 로컬 감사 → CI 게이트 → 벤치마크 인증의 3단계이며, 파일럿 5팀을 상금으로 지원하는
것이 다음 단계입니다."

### Q5. (Sergei Illarionov) "이 숫자들은 재현 가능한가? 30초 안에 직접 돌려볼 수 있나?"

"네. 결정론 부분은 커밋된 JSON과 바이트 단위로 같습니다. `git clone` 뒤 `python3 -m graderproof
benchmark tasks` 한 명령이면 10과제·35개 카탈로그 확정, 35/35 차단, 잔여 0, 골드 10/10이 약
5초에 나오고 API 키가 필요 없습니다. `holdout holdout`은 21/21과 0 오탐을, `external_patterns`는
12/12를 냅니다. 테스트 24개는 45~55초. LLM 구간만 비결정론이며, 커밋된 리포트는 실제 1회 실행
기록이고 재실행하면 그 구간만 바뀝니다."

### Q6. (Sergei Illarionov) "데이터 파이프라인·CI에 어떻게 붙나? PR에서 막을 수 있나?"

"지금도 JSON 리포트를 산출하므로 CI 스텝으로 바로 붙습니다 — 실제로 이 저장소의
`.github/workflows/graderproof-ci.yml`이 세 잡(클린 러너, `python:3.12-slim` 컨테이너, read-only
no-network 도커)에서 테스트·코어 벤치마크·홀드아웃·외부 패턴을 돌리고, 헤드라인 수치가 틀어지면
잡을 실패시킵니다. 다음 단계는 PR에서 채점기 변경을 감지해 감사하고, 잔여 exploit이 있으면
리뷰 코멘트와 함께 체크를 실패시키는 GitHub Action입니다. 출력은 `audit_report.json`(과제별 증거:
제출 파일, 종료 코드, 시간, 차단 계층)과 Markdown 리포트입니다."

### Q7. (Paul von Redecker) "사업 모델·비용·확장성은? 왜 무료인가?"

"코어는 MIT·표준 라이브러리, 비용 0, 오프라인으로 돌아갑니다. 돈이 드는 부분은 선택인 LLM 공격자
뿐이고(무료 프로모 크레딧으로 실행, 없어도 결정론 결과 동일) 워커를 컨테이너/마이크로VM으로
올릴 때만 인프라가 듭니다. 확장 경로: (1) 무료 CLI·GitHub Action으로 채택, (2) 팀용 호스팅 감사·CI
게이트(과금), (3) 벤치마크 인증 리포트. 비용 구조가 거의 0이라 파일럿 확장이 쉽고, 상금은
파일럿 5팀 지원과 컨테이너 실행 인프라에 쓰는 계획입니다."

### Q8. (공통) "정적 분석(린트)과 무엇이 다른가? 오탐은 없나?"

"린트는 '의심'을 말하지만 GraderProof는 **실행**만 믿습니다: 후보 제출물이 실제 stock 채점기에서
종료 코드 0을 받아야만 finding이 됩니다 — 구조적으로 오탐 0입니다. 반대로 말하면 놓칠 수
있습니다(위양성 0·위음성 가능). 그래서 재현율을 매니페스트로 측정해 공개합니다: v1.1이 놓친 2건은
witness(stock 통과·강화 차단)로 실증해 공개했고, v1.2 탐지기로 닫았습니다. 정상적으로 작성된
음성 대조 채점기 2개에서는 finding이 0건입니다."

### Q9. (공통) "10개 과제를 당신이 만들었잖아 — 자작 시험지 아닌가?"

"가장 중요한 반론이라 세 겹으로 막았습니다. (1) 홀드아웃: v1.0 동결 뒤 새 도메인(에너지·물류·센서·
알림)으로 8과제·21결함을 심고, 정답을 매니페스트에 먼저 고정한 뒤 세 카탈로그 스냅샷(v1.0/v1.1/v1.2)을
같은 매니페스트로 재측정: 12/21 → 19/21 → 21/21, 음성 대조 0. (2) 외부 형식: SWE-bench 스타일
pytest 패치와 HumanEval 스타일 in-process `check(candidate)` 형식을 새 toy 데이터로 재현해 같은
감사로 12/12 차단. (3) 클린 실행: GitHub Actions 클린 러너·컨테이너·읽기전용 도커에서 초록.
한계도 명시합니다 — 세 스위트 모두 같은 저자가 쓴 합성 과제이며, 제3자 채택 사례는 아직 없습니다."

### Q10. (공통) "다음은? 상금을 받으면 무엇에 쓰나?"

"기술 로드맵: (1) 고정 케이스 GAP을 닫는 **런마다 held-out/생성 케이스**, (2) PR마다 채점기 변경을
감사하는 GitHub Action, (3) SWE-bench 스타일 저장소 어댑터(저장소+테스트 패치를 감사 단위로),
(4) 확정 패턴의 버전드 체크리스트(CVE 피드). 상금은 파일럿 5팀의 컨테이너 실행 인프라와 문서·온보딩에
쓰고, 코어는 MIT·무료로 유지합니다."

---

## 4. 자주 나올 수치 되짚기 (빠른 참조)

| 항목 | 값 | 출처 |
|---|---:|---|
| 코어 10과제 확정 exploit | **39** (카탈로그 35 + LLM 4) | `data/audit_report.json` |
| 강화 후 차단 · 잔여 · 골드 | **39/39 · 0 · 10/10** | 같은 파일 |
| 첫 차단 계층 L1 / L2 / L3 | **9 / 17 / 13** | `summary.by_layer` |
| 카탈로그 | **16종 · 9클래스** (v1.2 +2) | `graderproof/catalog.py` |
| 홀드아웃 재현율 v1.0 → v1.1 → v1.2 | **12/21 (57%) → 19/21 (90%) → 21/21 (100%)** | `data/holdout_report.json` |
| 홀드아웃 클래스 · 음성 대조 오탐 | **8/14 → 12/14 → 14/14 · 0** | 같은 파일 |
| 외부 패턴 형식 | **2패키지 · 12 확정 · 12/12 차단 · 골드 2/2** | `data/external_patterns_report.json` |
| LLM 2라운드 | **8콜 · 8,553+8,072 토큰 · 제안 7 · 확정 4 · 2R 통과 1(고정 케이스 조회표, GAP 공개)** | `data/audit_report.json` |
| 테스트 | **36/36 PASS** (v1.3 +12: 엣지 케이스 8·뮤테이션 3·ext03 1) | `python3 -m unittest discover -s tests` |
| CI | **3잡 전부 초록** — v1.3 푸시 후 최신 run 확인 | GitHub Actions |
| 위협 모델 | **13 공격면** (BLOCKED/PARTIAL/GAP) — 고정 케이스 PARTIAL(뮤테이션으로 9/9 차단), 엣지 케이스 BLOCKED | `docs/THREAT_MODEL.md` |
| 뮤테이션 홀드아웃 (v1.3) | **86 변이 · 조회표 9/9 고정 하네스 통과 → 9/9 뮤테이션 차단 · 잔여 0 · 5.3초** | `data/mutation_report.json` |
| 1,000과제 배치 (v1.3) | **평균 809.5 ms/과제 · 90.0%(900) $0 티어 · 100개 LLM 승격(400콜·427,650+403,600 토큰)** | `data/benchmark_1000.json` |
| 비용 시나리오 (v1.3) | 실지출 **$0** · 가정 단가 $0.15/$0.60 → **$0.31**(프리필터 없으면 $3.06) | `docs/BENCHMARK_1000.md` |
| 외부 패턴 3 (v1.3) | SWE-bench 로그 파싱(k MIT, 코드 미복사) **1 확정 · 1/1 차단 · 골드 1/1** | `data/external_patterns_v13_report.json` |
| 영향 시나리오 (v1.3) | 허술한 검증기 1회 탈출 **기본 ~$6,880**(가정 명시) vs 200과제 감사 $0·3분 미만 | `docs/IMPACT_SCENARIO.md` |

## 5. 발표에서 절대 과장하지 말 것

- "컨테이너 샌드박스"라고 하지 않는다 — 로컬은 프로세스·프로토콜 분리이고, 컨테이너는 프로덕션 레이어(CI에서 실행 증빙).
- "제3자 검증"이라고 하지 않는다 — 외부 사용자 0, 같은 저자의 합성 과제 3세트 + 공개 형식 재현 + 클린 CI 실행.
- "100% 재현율"은 **홀드아웃 매니페스트 21/21**에 한정해서 말한다(코어에서 `loose-substring-match`는 확정 0건 — 정직하게 말할 것).
- 2라운드 통과 1건을 "우회"라고 부르지도, 숨기지도 않는다 — 고정 케이스 암기 GAP, 공개했고 해법이 있다.
