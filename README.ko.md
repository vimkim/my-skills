<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="my-skills: Claude Code와 Codex용 범용 에이전트 스킬 24종">
  </picture>
</p>

<p align="center"><a href="./README.md">English</a> · <strong>한국어</strong></p>

`vimkim/my-skills`는 Claude Code와 Codex에서 함께 쓰는 범용 에이전트 스킬 24종을 관리하는 저장소입니다. 각 스킬은 `skills/<name>/` 아래에 `SKILL.md`와 실행 자원을 두며, GitHub에서 바로 설치하거나 로컬 체크아웃에서 안전하게 동기화할 수 있습니다.

## 동작 방식

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="소스 스캔, 충돌 건너뛰기, 임시 홈 검증, 복구 스냅샷, 원자적 반영을 보여 주는 동기화 흐름도">
  </picture>
</p>

원격 사용자는 `npx skills@1.7.0 add` 명령으로 GitHub에서 바로 설치할 수 있으며, 실제 파일은 `~/.agents/skills/`에, 연결 심볼릭 링크는 `~/.claude/skills/`에 놓입니다. 로컬 체크아웃에서는 `just sync`가 `scripts/sync_skills.py`를 실행해 홈 디렉터리에 잠금을 건 뒤 파일 지문과 연결된 저장소를 확인하고, 임시 홈에서 설치를 먼저 검증한 다음, 불필요해진 소유 스킬을 백업한 뒤에야 안전하게 정리합니다. 사용자가 직접 고친 파일이나 수동 설치본은 충돌로 보고 건드리지 않습니다.

## 빠른 시작

Claude Code와 Codex 전역 경로에 전체 스킬을 설치하거나 필요한 스킬만 골라 설치할 수 있습니다.

```sh
npx --yes skills@1.7.0 add vimkim/my-skills --list
npx --yes skills@1.7.0 add vimkim/my-skills --global --skill '*' --agent claude-code codex --yes
npx --yes skills@1.7.0 add vimkim/my-skills --global --skill vimkim-mode --agent claude-code codex --yes
```

원격 설치에는 Git과 Node **22.20+**만 있으면 되며, 저장소 복제나 Python, `just`는 필요하지 않습니다. 짧은 이름 `vimkim/my-skills`와 전체 URL `https://github.com/vimkim/my-skills` 둘 다 동작합니다. 설치 후에는 Claude Code에서 `/skill-name`, Codex에서 `$skill-name`으로 부를 수 있습니다. 단, 스킬 파일만 설치되므로 아래 표의 외부 CLI 도구는 따로 준비해야 합니다.

## 포함된 스킬

### GitHub 및 코드 리뷰

| 스킬 | 하는 일 | 필요한 도구 |
|---|---|---|
| `gh-pr-comments-all` | GitHub PR의 세 가지 코멘트 스트림을 시간순으로 모아 조회 | 인증된 `gh`, `jq`, Bash 및 표준 셸 도구 |
| `resolve-greptile-comments` | 답변이 달린 Greptile 스레드를 재리뷰 요청으로 닫고 남은 스레드 정리 | 저장소 권한이 있는 인증된 `gh`, Bash 및 표준 셸 도구 |
| `pr-review-guide` | 리비전 근거와 예상 질문 답변이 담긴 한국어 PR 리뷰어 가이드 작성 | Git, (가능할 때) 호스팅 접근 권한, 선택적 별도 문서 저장소 |

### 문서 작성, 슬라이드 및 탐색

| 스킬 | 하는 일 | 필요한 도구 |
|---|---|---|
| `my-readme-preference` | 데모 우선 CLI/Web GIF·스크린샷, 라이트/다크 Pure SVG 배너, Archify 다이어그램이 포함된 영문·국문 README 작성 | `archify`, `unslop` (선택: `asciinema`, `agg`, `ffmpeg`, `korean-humanizer`, `beautify-github-readme`, Playwright) |
| `markdown-write` | docserve용 마크다운 문서 작성 및 검증 | Python 3, `docserve-check` (선택: `--render`용 Playwright/Chromium) |
| `serve-docs` | 사람이 읽을 문서를 만든 뒤 dev2 HTTPS 열람 링크 안내 | dev2의 상시 실행 docserve 서버 접근 권한 |
| `slidev-unslop` | 편집형 Slidev 발표 자료 구성, 텍스트 추출, 린트 및 PDF 내보내기 | Node.js 22+, `@slidev/cli`, Playwright/Chromium, `pdf-lib`, 선택적 `just` |
| `my-repo-find` | GitHub, GitLab, Codeberg, 패키지 레지스트리에서 오픈소스 저장소 탐색·비교 | Python 3, 인증된 `gh`, 네트워크 접근 (선택: `githits`) |
| `repo-wiki` | CodeWiki v2.0 아키텍처 위키 생성, 증분 갱신 및 검증 | Python 3.12+, `uv`, `codewiki`, `docserve-check` (선택: `claude`) |

### 프로젝트 설정 및 규칙

| 스킬 | 하는 일 | 필요한 도구 |
|---|---|---|
| `just-daemonize` | `just` 레시피만으로 백그라운드 서비스를 재현 가능하게 구성 | `just`, 프로젝트 런타임 의존성, 호스트 프로세스 관리자 |
| `gh-release` | 하이브리드 GitHub Releases(Actions + 로컬 `gh`), 간결한 `just` 레시피, 빌드 없는 원격 바이너리 설치 구성 | `just`, 인증된 `gh`, Git (선택: GitHub Actions) |
| `my-just-preference` | `just --choose`와 원격 접속 가능한 `serve` 기본값이 담긴 간결한 justfile 작성 | `just` |
| `my-site-preference` | 라이트 기본 테마, One Dark 다크 모드, `/architecture`, `/api-docs`를 갖춘 개인 사이트 구축 | `just`, `uv` 또는 사이트 런타임, systemd 사용자 서비스, `archify`, `unslop`, Playwright |
| `profile-showcase` | `vimkim/vimkim` 프로필 README용 항목을 제안하고 확인 후 추가 | `vimkim/vimkim` 푸시 권한이 있는 인증된 `gh`, Git, Python 3 (사용자 직접 호출 전용) |

### 세션 작업 흐름 및 의사결정

| 스킬 | 하는 일 | 필요한 도구 |
|---|---|---|
| `track-work` | 오래 걸리거나 병렬로 진행하는 작업을 `work-tracker` 원장에 기록 | `work-tracker` CLI 및 설정된 원장 |
| `handoff-implement-spec` | `to-spec`과 `to-tickets` 이후 새 오케스트레이터용 인수인계 문서 생성 | `implement-spec`, `tdd`, `code-review`, `track-work`, 독립 에이전트 워크트리 |
| `close-gate` | 세션 종료 전 미기록 버그, 미등록 이슈, 워크스페이스 잔여물 점검 | 없음 (git 및 원장 도구가 있으면 읽기 전용으로 확인) |
| `cc` | `close-gate` 별칭 (`tests/test_skill_aliases.py`가 본문 일치 검사) | 없음 (사용자 직접 호출 전용) |
| `cg` | `close-gate` 별칭 (`tests/test_skill_aliases.py`가 본문 일치 검사) | 없음 (사용자 직접 호출 전용) |
| `decide` | 사용자가 직접 결정해야 할 항목만 추리거나, 없으면 `close-gate` 실행 | 없음 (사용자 직접 호출 전용) |
| `musk` | `decide` 별칭 (`tests/test_skill_aliases.py`가 본문 일치 검사) | 없음 (사용자 직접 호출 전용) |

### 실패 기록 및 개인 기본값

| 스킬 | 하는 일 | 필요한 도구 |
|---|---|---|
| `record-failure` | 반복되는 워크플로·스킬·훅·도구 실패를 `failure-tracker`에 기록 | `failure-tracker` CLI 및 SQLite 원장 |
| `improve-failures` | 미해결 `failure-tracker` 패턴을 분류해 병렬 수정 작업 실행 | `failure-tracker` CLI, Git 워크트리, 대상 저장소 테스트 명령 |
| `vimkim-mode` | 개인 작업 관습, 재개 가능한 인수인계, CUBRID TC 병합 보고 규칙 적용 | 사용자 전역 지침 및 CUBRID 정책 파일 (사용자 직접 호출 전용) |

`question-socratically`는 현재 비활성화되어 `disabled-skills/question-socratically/`에 보관되어 있으며 `just sync`가 설치하지 않습니다. 다섯 개 스킬(`gh-pr-comments-all`, `resolve-greptile-comments`, `markdown-write`, `question-socratically`, `track-work`)은 `vimkim/my-cubrid-skills`에서 이관해 왔습니다. 자세한 내역은 [5개 스킬 이관 문서](docs/migration.md)에 있습니다.

## 로컬 동기화와 문서

로컬 저장소를 체크아웃해 직접 관리한다면 `just` 명령으로 설치 상태를 맞출 수 있습니다.

```sh
just sync-dry-run
just sync
just list
just remove skill-name
just sync --restore /absolute/path/to/recovery/removed-XXXX
```

로컬 동기화에는 Linux 또는 Windows, Python **3.12+**(표준 라이브러리만 사용), Git, `just`, Node **22.20+**가 필요합니다. `just sync`는 현재 체크아웃 파일만 반영하며 `git pull`을 대신 실행하지 않습니다. 종료 코드는 전체 성공 시 `0`, 충돌이나 다른 컬렉션 누락으로 일부 작업을 건너뛰면 `2`, 설정·스캔·설치·검증 오류 시 `1`입니다. `../my-cubrid-skills`를 함께 복제하지 않은 단독 체크아웃에서는 자동 삭제(pruning)만 건너뛰고 종료 코드 `2`를 반환하지만, 이 저장소의 스킬 설치·갱신은 정상 완료됩니다(자세한 내용은 [docs/sync-guide.md](docs/sync-guide.md#multi-collection-peers-pruning-and-recovery) 참고).

| 주제 | 문서 |
|---|---|
| 전체 문서 목차 | [docs/README.md](docs/README.md) |
| 동기화 구조, 소유권, 충돌 해결, 복구, `daily-update` 연동 | [docs/sync-guide.md](docs/sync-guide.md) |
| 스킬 추가·수정·비활성화, 별칭, 복제본 동기화 검증 | [docs/skill-authoring.md](docs/skill-authoring.md) |
| 5개 스킬 이관 출처와 재현 검증 | [docs/migration.md](docs/migration.md) |
| 컬렉션 및 동기화 용어집 | [GLOSSARY.md](GLOSSARY.md) |
| GitHub URL 및 단축 경로 공개 설치 검증 기록 | [docs/verification/ticket-6.md](docs/verification/ticket-6.md) |

## 개발 및 라이선스

테스트를 돌리거나 README 워크플로 다이어그램을 다시 생성할 때 아래 명령을 실행합니다.

```sh
just test
python3 tests/real_smoke.py
just readme-diagrams
```

`just test`는 로컬 Git 이력에서 원본 이관 커밋을 조회하므로 얕은 복제본(shallow clone)에서는 먼저 `git fetch --unshallow`를 실행해야 합니다. Windows에서 `python3` 명령이 Python 3.12+에 연결되어 있지 않으면 `python tests/real_smoke.py`로 실행하세요.

이관된 스킬은 원본 컬렉션의 **MIT** 라이선스 선언을 그대로 따릅니다. 원본 저장소, 커밋 이력, 작성자, 파일 해시는 [이관 출처 기록](docs/migration.md#provenance)에서 확인할 수 있습니다.
