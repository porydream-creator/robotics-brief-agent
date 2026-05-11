# Skill: source-collector

## 역할
7개 소스(arXiv, Semantic Scholar, Twitter, YouTube, GitHub, Google News, LinkedIn)에서
로보틱스 관련 원시 데이터를 수집하여 step1_raw.json을 생성한다.

## 진입점
```bash
python .claude/skills/source-collector/scripts/collect_all.py \
  <sources_config_path> \
  <output_dir>
```

## 출력
- `{output_dir}/step1_raw.json`
- `{output_dir}/step1_errors.json` (실패 소스 기록, 선택적)

## 소스별 스크립트
| 스크립트 | 소스 | API 키 필요 |
|---------|------|-----------|
| arxiv_collector.py | arXiv API | 없음 |
| semantic_scholar_collector.py | Semantic Scholar | SEMANTIC_SCHOLAR_API_KEY |
| twitter_collector.py | X/Twitter Free | TWITTER_BEARER_TOKEN |
| youtube_collector.py | YouTube Data API | YOUTUBE_DATA_API_KEY |
| github_collector.py | GitHub API | GITHUB_TOKEN |
| news_collector.py | Google News RSS | 없음 |
| linkedin_collector.py | Google News (인물 검색) | 없음 |

## 참조 설정
`.claude/skills/source-collector/references/sources_config.json`
