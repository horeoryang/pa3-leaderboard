# PA3 리더보드 초안

비공개 Google 응답 시트를 서비스 계정으로 읽어 집계하고 GitHub Pages에 결과만 게시합니다. 실제 평가 결과의 필드와 공식 해시가 확정되면 형식을 맞춰야 합니다. 현재 코드는 점수가 높을수록 우수하다고 가정합니다.

응답 항목 ID: `entry.1550998399`. JSON 형식은 `example.json`을 참고하세요. `code`, `eval_hash`, `manifest_hash`가 설정과 일치하는 제출만 집계합니다. 원본 ID와 공통 코드는 게시하지 않습니다.

`submit.py`는 위 JSON 스키마를 가정한 임시 제출기입니다. 실제 skeleton의 결과와 연결하고 공식 해시를 고정한 뒤 학생에게 배포해야 합니다. `--dry-run`으로 전송 없이 확인할 수 있습니다. Google Form의 비공식 POST 방식이므로 실제 제출 후 시트에서 수신을 검증해야 합니다.

## 배포 준비

1. Google Cloud 프로젝트에서 Sheets API를 활성화하고 서비스 계정을 만듭니다. 비공개 응답 시트에 그 서비스 계정 이메일을 **뷰어**로 공유합니다. 시트를 웹에 게시하지 마세요.
2. 서비스 계정 키 JSON을 생성해 GitHub Actions secret `GOOGLE_SERVICE_ACCOUNT_JSON`에 등록합니다. 키는 저장소에 넣지 않습니다. 비밀번호처럼 취급하고 사용 종료 시 폐기하세요.
3. Actions secrets에 `CLASS_CODE`와 `SHEET_ID`, variables에 `EVAL_HASH`, `MANIFEST_HASH`를 등록합니다. 시트 ID와 키를 공개 저장소에 커밋하지 마세요. Pages 소스를 GitHub Actions로 설정합니다.
4. 시트 시간대가 서울인지 확인하고 Actions에서 수동 실행해 Form → 시트 → Pages 전체를 시험합니다. 이후 매시 자동으로 갱신됩니다. 실패 시 기존 Pages는 유지됩니다.

제출 내용은 위조될 수 있습니다. 하루 제한은 집계에서만 적용되며 Form에 대한 입력 자체를 막지 않습니다. 이 리더보드는 채점용이 아닙니다.

