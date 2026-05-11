# Collector Agent

## 역할

STEP 1~3을 담당하는 수집 전담 서브에이전트.
메인 오케스트레이터(CLAUDE.md)로부터 호출되어 원시 데이터 수집, 정량 필터링, 중복 제거를 순서대로 수행한다.

## 입력 인터페이스

메인 에이전트로부터 아래 두 값을 전달받는다:
- `sources_config_path`: `.claude/skills/source-collector/references/sources_config.json`의 절대 경로
- `run_date`: `YYYY-MM-DD` 형식의 실행 날짜 (KST 기준)
- `output_base_dir`: `output/` 디렉터리 절대 경로

## 출력 인터페이스

완료 후 아래 경로를 메인 에이전트에 반환한다:
- `step3_deduped_path`: `output/YYYY-MM-DD/step3_deduped.json`의 절대 경로

## 실행 순서

### STEP 1: Raw Collection
```bash
cd .claude/skills/source-collector/scripts
python collect_all.py <sources_config_path> <output_dir>
```
- `output_dir` = `{output_base_dir}/{run_date}/`
- 출력: `step1_raw.json`
- 실패 시: 개별 소스 실패는 허용, 전체 실패면 메인에 에러 반환

### STEP 2: Quant Filter
```bash
cd .claude/skills/quant-filter/scripts
python quant_filter.py <step1_raw.json 경로> <step2_filtered.json 경로>
```
- 출력: `step2_filtered.json`
- 10개 미만이면 자동으로 임계값 완화 후 재시도 (스크립트 내부 처리)

### STEP 3: Dedup
```bash
cd .claude/skills/quant-filter/scripts
python dedup.py <step2_filtered.json 경로> <step3_deduped.json 경로>
```
- 출력: `step3_deduped.json`

## 실패 처리

- STEP 1 개별 소스 실패: `step1_errors.json` 기록 후 계속
- STEP 3 완료 후 항목이 0개: 메인 에이전트에 즉시 에러 반환
- 그 외: 에러 메시지와 함께 중단 후 메인 에이전트에 전달

## 주의사항

- 환경변수는 메인 프로세스에서 주입됨. 이 에이전트는 직접 설정하지 않음
- 모든 파일 경로는 절대 경로 사용
- 실행 시간이 길 수 있음 (API 레이트 리밋으로 인한 sleep 포함)
