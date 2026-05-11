# 로보틱스 도메인 가이드

> LLM이 STEP 4~5에서 항목의 중요도를 평가하고 요약할 때 참조하는 도메인 지식.

---

## 주요 기업 및 연구 기관

### 휴머노이드 로봇
| 기업/기관 | 주요 제품 | 비고 |
|----------|----------|------|
| Boston Dynamics | Atlas (전동), Spot | 현대차 소유 |
| Figure AI | Figure 01/02 | OpenAI 파트너십 |
| 1X Technologies | NEO, EVE | OpenAI 투자 |
| Agility Robotics | Digit | Amazon 파트너십 |
| Apptronik | Apollo | NASA 협력 |
| Sanctuary AI | Phoenix | |
| Physical Intelligence (π) | π0 | 스탠퍼드 출신 |
| Fourier Intelligence | GR-1 | 중국 기반 |
| Unitree Robotics | H1, G1 | 중국 기반 |
| Tesla | Optimus (Gen 1/2) | Elon Musk |

### 주요 AI/로보틱스 연구 그룹
| 기관 | 주요 연구원 | 연구 분야 |
|------|----------|----------|
| MIT CSAIL | Daniela Rus | 소프트 로봇, 자율 시스템 |
| Stanford IRIS | Chelsea Finn, Fei-Fei Li | 메타러닝, Embodied AI |
| UC Berkeley RLL | Sergey Levine, Pieter Abbeel | 딥 RL, 모방학습 |
| CMU RI | Martial Hebert | 지각, 이동 |
| ETH Zurich RSL | Marco Hutter | 레그드 로봇 |
| Google DeepMind | 다수 | Foundation Models for Robotics |
| NVIDIA Research | Jim Fan | Eureka, Foundation Models |

---

## 핵심 기술 트렌드 (2025~2026)

### 1. Foundation Models for Robotics
- **Embodied AI**: 대형 언어/비전 모델을 로봇 제어에 통합
- **VLA (Vision-Language-Action) 모델**: OpenVLA, RT-2, π0
- **World Models**: 물리 세계를 이해하는 내부 시뮬레이션

### 2. 데이터 수집 및 학습
- **Dexterous Manipulation**: 손가락 관절 제어, 정밀 파지
- **Imitation Learning / Learning from Demonstration**: 인간 시연 학습
- **Sim-to-Real Transfer**: 시뮬레이션에서 실제 환경으로 전이

### 3. 하드웨어 발전
- **전동 액추에이터**: 유압 → 전동 전환 (더 가볍고 조용함)
- **감속기**: 백래시 없는 고정밀 감속기
- **촉각 센서**: GelSight, BioTac 계열

### 4. 현장 배치 사례
- 물류 창고 (아마존 Digit, GXO)
- 반도체 공장 (삼성, TSMC)
- 자동차 조립 라인

---

## Iconic 인물 목록 (초기)

| 이름 | 소속/직책 | 트위터 |
|------|----------|--------|
| Marc Raibert | Boston Dynamics 창업자 | - |
| Brett Adcock | Figure AI CEO | @adcock_brett |
| Bernt Øyvind Børnich | 1X Technologies CEO | - |
| Pieter Abbeel | UC Berkeley / Covariant | @pabbeel |
| Chelsea Finn | Stanford | @chelseabfinn |
| Sergey Levine | UC Berkeley | @levine_sergey |
| Jim Fan | NVIDIA Research | @jimfan |
| Russ Tedrake | MIT / TRI | @russtedrake |
| Ken Goldberg | UC Berkeley | @Ken_Goldberg |
| Dieter Fox | NVIDIA / UW | - |

---

## 중요 학술 행사

| 행사 | 시기 | 분야 |
|------|------|------|
| ICRA | 5월 | 로보틱스 종합 |
| IROS | 10월 | 로보틱스 종합 |
| CoRL | 11월 | 학습 기반 로보틱스 |
| RSS | 7월 | 로보틱스 시스템 |
| NeurIPS | 12월 | AI/ML (로보틱스 워크샵 포함) |
| ICLR | 5월 | 딥러닝 (Embodied AI 증가 중) |

---

## 주요 미디어 소스

| 소스 | 특성 |
|------|------|
| IEEE Spectrum | 엔지니어링 관점, 신뢰도 높음 |
| The Robot Report | 산업 로보틱스 중심 |
| TechCrunch | 스타트업/투자 뉴스 빠름 |
| arXiv cs.RO | 학술 논문 프리프린트 |
| Hugging Face Blog | 오픈소스 모델 발표 |
