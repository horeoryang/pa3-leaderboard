# PA3 참고용 리더보드

PA3 skeleton의 제출 JSON을 Google Form 응답 시트에서 읽어 집계하고 GitHub Pages에 표시합니다. 리더보드는 채점에 사용하지 않습니다. 학생 제출기는 이 저장소가 아닌 PA3 skeleton의 `submit.py`입니다.

Form 응답 탭의 CSV는 웹에 게시되어 있으며 주소를 아는 사람은 모든 원본 응답을 볼 수 있습니다. 닉네임에 개인정보를 쓰지 마세요. CSV 주소와 원본 응답은 저장소에 넣지 마세요. 랜덤 ID는 닉네임 중복 구분용이며 인증 또는 위조 방지 수단이 아닙니다.

## 설정

- GitHub Actions secret `SHEET_CSV_URL`: 웹 게시된 응답 시트 CSV 주소.
- Actions variables `EVAL_HASH`, `MANIFEST_HASH`: 공식 평가 설정 및 manifest의 SHA-256. 평가 가중치가 바뀌면 갱신해야 합니다.
- 선택 variable `FLOPS_LIMIT`: 조교가 정한 FLOPs 한도. 비어 있으면 한도 미정으로 표시합니다. 학습 시간 한도는 현재 14,400초입니다.
- `moderation.json`: 차단할 닉네임과 전체 client ID. JSON 파일은 공개되므로 민감한 내용을 넣지 마세요.
- GitHub Pages 소스는 GitHub Actions로 설정합니다. 매시 17분에 실행되며, 수동 실행 시 빈 화면 미리보기를 선택할 수 있습니다.

집계기는 현재 skeleton의 schema 1, `client_id`, `flops_used`, `train_time_s`, `eval_config_sha256`, `manifest_sha256` 형식을 읽습니다. 음수 종합 점수 및 1보다 큰 LPIPS를 허용합니다. 같은 닉네임과 ID의 최고 점수를 표시하며, ID별 하루 최초 10개 제출만 집계합니다. 예산 초과는 제외하지 않고 표시합니다. Sheet 시간대가 한국 시간인지 확인하세요.

집계기는 공통 코드를 확인하지 않습니다. 기존 skeleton 제출기가 `class_code`를 전송할 수 있으므로 skeleton 쪽에서 해당 필드를 제거하기 전까지는 그 값이 응답 원본에 남을 수 있습니다.

