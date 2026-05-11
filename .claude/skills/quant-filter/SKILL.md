# Skill: quant-filter

## 역할
step1_raw.json을 정량 기준으로 필터링하고 중복을 제거한다.

## 진입점

### STEP 2: 정량 필터
```bash
python .claude/skills/quant-filter/scripts/quant_filter.py \
  <step1_raw.json> \
  <step2_filtered.json>
```

### STEP 3: 중복 제거
```bash
python .claude/skills/quant-filter/scripts/dedup.py \
  <step2_filtered.json> \
  <step3_deduped.json>
```
