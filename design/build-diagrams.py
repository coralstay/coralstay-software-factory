#!/usr/bin/env python3
# ---
# title: build-diagrams
# description: design/diagrams의 DOT·mermaid 원본을 라이트/다크 테마 대응 독립 SVG로 렌더하는 AE-01·AE-09 준수 빌드 CLI
# authors: [coralstay, ai-antigravity]
# license: AGPL-3.0-only
# status: draft
# task: TASK-23
# created_date: '2026-11-06'
# updated_date: '2026-12-17'
# ---
# [왜] 설계 문서의 그림을 SVG 를 직접 고치는 방식으로 두면 원본이 없어 diff · 리뷰가 안 되고, 문서의 라이트 · 다크 테마를 따라가지 못했다.
#   또한 기존 스크립트는 --version · 알 수 없는 플래그 처리가 없어 트레이스백이 노출되고, 표준 파이프 JSON/NDJSON 출력과
#   --files-from - 파이프 입력이 없어 타 명령줄 도구와 조합할 수 없었다(TASK-23, AE-01, AE-09).
# [동작] 입력: CLI 옵션(--dry-run, --dir, --format text|json|ndjson, --json, --files-from -, --version)과 *.dot · *.mmd 원본 →
#   처리: dot(또는 mermaid-cli) 렌더 후 센티넬 hex 색을 CSS 변수(var(--diagram-*))로 치환하고 라이트/다크 <style> 삽입 →
#   출력: .svg 생성물 및 텍스트 또는 RFC 8259 5키 JSON/NDJSON 봉투(SIGPIPE 종료 코드 141, 오류 시 stderr + exit 1/2).
# [확인] `cli-audit ~/githubs/bin/build-diagrams --pipe-probe "--dry-run --json" --strict` 6/6 PASS,
#   `arch-fitness.py --strict`, `ruff check`, `source-header lint --strict`로 검증한다.
# [한계] 실제 렌더링에는 Graphviz dot(및 mermaid용 npx+Chrome)이 필요하며, --dry-run은 외부 도구 없이 계획만 산출한다.
"""design/diagrams/*.dot (·.mmd) → design/diagrams/<이름>.svg 독립 SVG 렌더 CLI."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from typing import TextIO

CLI_VERSION = "1.0.0"
MAX_PIPE_STDIN_BYTES = 2 * 1024 * 1024
_STDIN_BYTE_CHUNK = 65536
_STDIN_CHAR_CHUNK = 16384
ROOT = pathlib.Path(__file__).resolve().parent
DIA = ROOT / "diagrams"
BUILD_MARK = 'data-generated-by="design/build-diagrams.py"'  # ---- 1

TOKENS = {  # ---- 2
    "#f00001": "var(--diagram-ink)", "#f00002": "var(--diagram-muted)",
    "#f00003": "var(--diagram-line)", "#f00004": "var(--diagram-surface)",
    "#f00005": "var(--diagram-surface-2)", "#f00006": "var(--diagram-accent)",
    "#f00007": "var(--diagram-accent-bg)", "#f00008": "var(--diagram-accent-ink)",
    "#f00009": "var(--diagram-impl)", "#f0000a": "var(--diagram-impl-bg)",
    "#f0000b": "var(--diagram-review)", "#f0000c": "var(--diagram-review-bg)",
    "#f0000d": "var(--diagram-verify)", "#f0000e": "var(--diagram-verify-bg)",
    "#f0000f": "var(--diagram-logger)", "#f00010": "var(--diagram-logger-bg)",
}
MERMAID_TOKENS = {  # ---- 3
    "#262b34": "var(--diagram-ink)", "#000000": "var(--diagram-ink)",
    "#f2f3f5": "var(--diagram-surface)", "#eaeaea": "var(--diagram-surface-2)",
    "#9aa4b8": "var(--diagram-line)", "#a8adb8": "var(--diagram-muted)",
    "#edf2ae": "var(--diagram-accent-bg)", "#fff5ad": "var(--diagram-accent-bg)",
    "#575247": "var(--diagram-muted)", '"#666"': '"var(--diagram-line)"',
    '"#999"': '"var(--diagram-line)"',
}
LIGHT = {  # ---- 4
    "ink": "#1a2330", "muted": "#51616c", "line": "#c9d3d8",
    "surface": "#ffffff", "surface-2": "#eaf0f2",
    "accent": "#0e7c86", "accent-bg": "#d8eeef", "accent-ink": "#08565d",
    "impl": "#2b6cb0", "impl-bg": "#dbe9f7", "review": "#7c3aed", "review-bg": "#ece3fc",
    "verify": "#2f855a", "verify-bg": "#def0e6", "logger": "#5b6b78", "logger-bg": "#e4e9ec",
}
DARK = {
    "ink": "#e7eef2", "muted": "#9aaab4", "line": "#2e3d47",
    "surface": "#182129", "surface-2": "#1f2a33",
    "accent": "#3fc4ce", "accent-bg": "#163238", "accent-ink": "#8ee3e9",
    "impl": "#7db3e8", "impl-bg": "#1c2c3d", "review": "#b79bf5", "review-bg": "#291f3d",
    "verify": "#7cd1a3", "verify-bg": "#173226", "logger": "#a6b4bd", "logger-bg": "#232e36",
}
FONT = '"IBM Plex Sans", ui-sans-serif, system-ui, sans-serif'


def _format_css_vars(theme_map: dict[str, str]) -> str:
    return " ".join(f"--diagram-{key}: {value};" for key, value in theme_map.items())


def theme_style() -> str:
    """라이트 기본 및 다크 미디어 쿼리 CSS 변수 스타일 블록을 생성한다."""
    return (
        f"<style>:root {{ {_format_css_vars(LIGHT)} }}\n"
        f"@media (prefers-color-scheme: dark) {{ :root {{ {_format_css_vars(DARK)} }} }}</style>"
    )


def tokenize(svg: str) -> str:
    """센티넬 및 기본 Mermaid hex 색상을 CSS 변수 토큰으로 치환한다."""
    for table in (TOKENS, MERMAID_TOKENS):  # ---- 5
        for sentinel, css_var in table.items():
            svg = svg.replace(sentinel, css_var).replace(sentinel.upper(), css_var)
    return svg


def finish(svg: str, name: str, mermaid: bool) -> str:
    """정리 · 토큰화 · 테마 <style> 삽입을 거쳐 독립 SVG 문서를 만든다."""
    svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>\s*", "", svg, flags=re.DOTALL)
    svg = re.sub(r"<!--.*?-->\s*", "", svg, flags=re.DOTALL)
    svg = re.sub(r'<polygon fill="white"[^/]*/>\s*', "", svg)  # ---- 6
    svg = tokenize(svg)
    if not mermaid:
        svg = re.sub(r'font-family="[^"]*"', f"font-family='{FONT}'", svg)

    def fix_root(match: re.Match[str]) -> str:
        tag = match.group(0)
        if mermaid:  # ---- 7
            viewbox = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', tag)
            tag = re.sub(r'\s(width|height|style|role|aria-roledescription)="[^"]*"', "", tag)
            if viewbox:
                tag = tag.replace("<svg", f'<svg width="{viewbox.group(3)}" height="{viewbox.group(4)}"', 1)
        if "xmlns=" not in tag:
            tag = tag.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        return tag.replace("<svg", f'<svg {BUILD_MARK} role="img" aria-label="{name}"', 1)

    svg = re.sub(r"<svg\b[^>]*>", fix_root, svg, count=1)
    svg = re.sub(r"(<svg\b[^>]*>)", lambda match: match.group(1) + "\n" + theme_style(), svg, count=1)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg.strip() + "\n"


def render_mmd(source_path: pathlib.Path, diagrams_dir: pathlib.Path, log_stream: TextIO) -> str | None:
    """mermaid 소스를 mermaid-cli로 렌더한다. 실패하면 None(기존 SVG 유지 판단은 호출자)."""
    with tempfile.TemporaryDirectory() as temp_directory:
        raw_svg_path = pathlib.Path(temp_directory) / f"{source_path.stem}.svg"
        command = [
            "npx", "-y", "@mermaid-js/mermaid-cli@11",
            "-i", str(source_path), "-o", str(raw_svg_path),
            "-c", str(diagrams_dir / "mermaid-theme.json"), "-b", "transparent",
        ]
        process_env = dict(os.environ)
        process_env.setdefault(
            "PUPPETEER_EXECUTABLE_PATH",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        )
        print(f"  {source_path.stem}: mermaid-cli 렌더 중…", file=log_stream)
        completed = subprocess.run(command, capture_output=True, text=True, env=process_env, check=False)  # ---- 8
        if completed.returncode or not raw_svg_path.exists():
            stderr_lines = completed.stderr.strip().splitlines()
            last_line = stderr_lines[-1] if stderr_lines else ""
            print(f"    ! mermaid-cli 실패 — {last_line}", file=log_stream)
            return None
        return finish(raw_svg_path.read_text(encoding="utf-8"), source_path.stem, mermaid=True)


def render_dot(source_path: pathlib.Path) -> str:
    """Graphviz dot으로 .dot 원본을 테마 토큰화 SVG로 렌더한다."""
    completed = subprocess.run(["dot", "-Tsvg", str(source_path)], capture_output=True, text=True, check=False)  # ---- 9
    if completed.returncode:
        raise RuntimeError(f"dot 실패: {source_path}\n{completed.stderr.strip()}")
    return finish(completed.stdout, source_path.stem, mermaid=False)


def _extract_path_from_record(record: dict[str, object]) -> str | None:
    for candidate_key in ("source", "path", "relative_path", "rel_path", "file", "file_path"):
        value = record.get(candidate_key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _parse_pipe_json_paths(parsed: object) -> list[str] | None:
    if not isinstance(parsed, dict):
        return None
    for list_key in ("items", "results"):
        entries = parsed.get(list_key)
        if isinstance(entries, list):
            return [
                candidate
                for entry in entries
                if isinstance(entry, dict)
                for candidate in (_extract_path_from_record(entry),)
                if candidate is not None
            ]
    single = _extract_path_from_record(parsed)
    return [single] if single is not None else []


def _parse_single_pipe_line(line: str) -> str | None:
    if not line:
        return None
    if not line.startswith("{"):
        return line
    parsed_line = json.loads(line)
    if isinstance(parsed_line, dict):
        return _extract_path_from_record(parsed_line)
    return None


def _validate_pipe_text(chunk: str) -> None:
    if "\x00" in chunk:
        raise ValueError("--from-stdin / --files-from 표준입력에 허용되지 않은 NUL 바이트가 포함되어 있습니다")
    if any(0xD800 <= ord(character) <= 0xDFFF for character in chunk):
        raise ValueError("--from-stdin / --files-from 표준입력에 단독 서로게이트가 포함되어 있습니다")


def _read_bounded_stdin_text(stdin_stream: TextIO) -> str:
    raw_buffer = getattr(stdin_stream, "buffer", None)
    if raw_buffer is not None:
        byte_chunks: list[bytes] = []
        total_bytes = 0
        while True:
            chunk_bytes = raw_buffer.read(_STDIN_BYTE_CHUNK)
            if not chunk_bytes:
                break
            total_bytes += len(chunk_bytes)
            if total_bytes > MAX_PIPE_STDIN_BYTES:
                raise ValueError("--from-stdin / --files-from 표준입력이 2 MiB 제한을 초과했습니다")
            byte_chunks.append(chunk_bytes)
        try:
            decoded_text = b"".join(byte_chunks).decode("utf-8")
        except UnicodeDecodeError as decode_error:
            raise ValueError(f"--from-stdin / --files-from 표준입력 UTF-8 디코딩 실패: {decode_error.reason}") from decode_error
        _validate_pipe_text(decoded_text)
        return decoded_text
    text_chunks: list[str] = []
    total_bytes = 0
    while True:
        chunk_text = stdin_stream.read(_STDIN_CHAR_CHUNK)
        if not chunk_text:
            break
        _validate_pipe_text(chunk_text)
        total_bytes += len(chunk_text.encode("utf-8"))
        if total_bytes > MAX_PIPE_STDIN_BYTES:
            raise ValueError("--from-stdin / --files-from 표준입력이 2 MiB 제한을 초과했습니다")
        text_chunks.append(chunk_text)
    return "".join(text_chunks)


def read_pipe_sources(stdin_stream: TextIO) -> list[pathlib.Path]:
    """표준입력 파이프에서 .dot/.mmd 대상 경로를 유계(2 MiB) 읽기한다."""
    raw_text = _read_bounded_stdin_text(stdin_stream)
    stripped = raw_text.strip()
    if not stripped:
        return []
    if stripped.startswith("{"):
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            parsed = None
        extracted = _parse_pipe_json_paths(parsed)
        if extracted is not None:
            return [pathlib.Path(entry) for entry in sorted(dict.fromkeys(extracted))]
    collected = [
        candidate
        for raw_line in raw_text.splitlines()
        for candidate in (_parse_single_pipe_line(raw_line.strip()),)
        if candidate is not None
    ]
    return [pathlib.Path(entry) for entry in sorted(dict.fromkeys(collected))]


def build_parser() -> argparse.ArgumentParser:
    """POSIX/AE-01/AE-09 준수 build-diagrams CLI 파서를 구성한다."""
    parser_kwargs: dict[str, object] = {"color": False} if sys.version_info >= (3, 14) else {}
    parser = argparse.ArgumentParser(
        prog="build-diagrams",
        description=(
            "build-diagrams — design/diagrams/*.dot 및 *.mmd 원본을 라이트·다크 테마 대응 SVG로 렌더링합니다.\n\n"
            "Examples:\n"
            "  build-diagrams --dry-run --json\n"
            "  build-diagrams --dry-run --format ndjson | build-diagrams --from-stdin --dry-run --json"
        ),
        epilog=(
            "Exit Codes:\n"
            "  0    정상 완료 또는 계획 산출 성공\n"
            "  1    렌더러 실패 또는 소스 파일 없음\n"
            "  2    알 수 없는 옵션 또는 입력 오류\n"
            "  141  하류 파이프 조기 종료(SIGPIPE)\n\n"
            "Environment:\n"
            "  NO_COLOR   비어 있지 않은 값 설정 시 ANSI 제어문자 출력 금지"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        **parser_kwargs,
    )
    parser.add_argument("sources", nargs="*", help="렌더할 .dot/.mmd 파일 경로(생략 시 --dir 전체 스캔)")
    parser.add_argument("--dir", dest="diagrams_dir", type=pathlib.Path, default=DIA, help="다이어그램 디렉터리")
    parser.add_argument("--from-stdin", action="store_true", help="표준입력 파이프(줄·JSON·NDJSON)에서 경로 수신")
    parser.add_argument("--files-from", dest="files_from", default=None, help="하위 호환 별칭: 표준입력('-') 파이프에서 경로 읽기")
    parser.add_argument("--dry-run", action="store_true", help="외부 렌더러 실행 및 파일 쓰기 없이 계획만 출력")
    parser.add_argument("--format", choices=("text", "json", "ndjson"), default="text", dest="output_format", help="출력 형식 (text | json | ndjson)")
    parser.add_argument("--json", dest="json_output", action="store_true", help="RFC 8259 JSON 파이프 봉투 출력(--format json 단축)")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {CLI_VERSION}")
    return parser


def _validate_explicit_sources(
    explicit_sources: list[pathlib.Path],
    *,
    positional_sources: Sequence[pathlib.Path] = (),
) -> list[pathlib.Path]:
    for source_path in positional_sources:
        if not source_path.is_file():
            raise RuntimeError(f"소스 파일을 찾을 수 없습니다: {source_path}")
    filtered = sorted(
        {path for path in explicit_sources if path.suffix in (".dot", ".mmd")},
        key=str,
    )
    for source_path in filtered:
        if not source_path.is_file():
            raise RuntimeError(f"소스 파일을 찾을 수 없습니다: {source_path}")
    return filtered


def _resolve_sources(args: argparse.Namespace) -> tuple[list[pathlib.Path], bool]:
    for raw_source in args.sources:
        _validate_pipe_text(raw_source)
    explicit_mode = bool(args.sources) or bool(args.from_stdin) or args.files_from is not None
    positional_sources = [pathlib.Path(item) for item in args.sources]
    explicit_sources = list(positional_sources)
    if args.from_stdin:
        explicit_sources.extend(read_pipe_sources(sys.stdin))
    if args.files_from is not None:
        if args.files_from != "-":
            raise ValueError("--files-from 옵션은 표준입력('-')만 지원합니다")
        explicit_sources.extend(read_pipe_sources(sys.stdin))
    if explicit_mode:
        return _validate_explicit_sources(explicit_sources, positional_sources=positional_sources), True
    diagrams_dir = args.diagrams_dir
    if not diagrams_dir.is_dir():
        raise RuntimeError(f"다이어그램 디렉터리를 찾을 수 없습니다: {diagrams_dir}")
    return sorted(diagrams_dir.glob("*.dot")) + sorted(diagrams_dir.glob("*.mmd")), False


def _render_single_source(
    source_path: pathlib.Path,
    diagrams_dir: pathlib.Path,
    *,
    dry_run: bool,
    log_stream: TextIO,
) -> dict[str, object]:
    target_path = source_path.with_suffix(".svg")
    if dry_run:
        return {
            "path": str(target_path),
            "source": str(source_path),
            "kind": source_path.suffix.lstrip("."),
            "status": "planned",
            "bytes": target_path.stat().st_size if target_path.is_file() else 0,
        }
    if source_path.suffix == ".dot":
        svg_text = render_dot(source_path)
    else:
        svg_text = render_mmd(source_path, diagrams_dir, log_stream)  # ---- 10
        if svg_text is None:  # ---- 11
            if not target_path.exists():
                raise RuntimeError(f"mermaid-cli 실패, 대체할 SVG도 없다: {source_path}")
            existing = target_path.read_text(encoding="utf-8")
            if BUILD_MARK in existing:
                print(f"    기존 {target_path.name}을 그대로 둔다", file=log_stream)
                return {"path": str(target_path), "source": str(source_path), "kind": "mmd", "status": "kept", "bytes": len(existing)}
            svg_text = finish(existing, source_path.stem, mermaid=True)
            print(f"    기존 원시 {target_path.name}을 토큰화해 쓴다", file=log_stream)
    target_path.write_text(svg_text, encoding="utf-8")
    print(f"  {target_path.name}: {len(svg_text):,} bytes", file=log_stream)
    return {"path": str(target_path), "source": str(source_path), "kind": source_path.suffix.lstrip("."), "status": "written", "bytes": len(svg_text)}


def _emit_results(items: list[dict[str, object]], diagrams_dir: pathlib.Path, dry_run: bool, output_format: str) -> None:
    if output_format == "ndjson":
        for item in items:
            record = {"schema_version": 1, "tool": "build-diagrams", "command": "build", "verdict": "PASS", **item}
            print(json.dumps(record, ensure_ascii=False), flush=True)
        return
    if output_format == "json":
        payload = {
            "schema_version": 1,
            "tool": "build-diagrams",
            "command": "build",
            "verdict": "PASS",
            "summary": {"total": len(items), "dry_run": dry_run, "dir": str(diagrams_dir)},
            "items": items,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    verb = "계획(dry-run)" if dry_run else "완료"
    print(f"{verb} — SVG {len(items)}개 → {diagrams_dir}")


def _silence_broken_pipe_stdout() -> None:
    try:
        devnull_fd = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(devnull_fd, sys.stdout.fileno())
        finally:
            os.close(devnull_fd)
    except (OSError, ValueError, AttributeError):
        pass


def _emit_error(output_format: str, code: str, message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    error_object = {
        "code": code,
        "message": message,
        "target": None,
        "fix": "대상 .dot/.mmd 경로와 --dir 옵션을 확인한 뒤 `build-diagrams --help`를 참고하세요.",
    }
    if output_format == "json":
        payload = {
            "schema_version": 1,
            "tool": "build-diagrams",
            "command": "build",
            "verdict": "FAIL",
            "summary": {"total": 0, "error": message},
            "items": [],
            "error": error_object,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        sys.stdout.flush()
    elif output_format == "ndjson":
        record = {
            "schema_version": 1,
            "tool": "build-diagrams",
            "command": "build",
            "verdict": "FAIL",
            "error": error_object,
        }
        print(json.dumps(record, ensure_ascii=False), flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI 진입점 (0 성공, 1 런타임/소스 없음, 2 사용법 오류, 141 SIGPIPE)."""
    output_format = "text"
    try:
        args = build_parser().parse_args(argv)
        output_format = "json" if args.json_output else args.output_format
        log_stream = sys.stderr if output_format in ("json", "ndjson") else sys.stdout
        sources, explicit_mode = _resolve_sources(args)
        if not sources and not explicit_mode:
            raise RuntimeError(f"소스 없음: {args.diagrams_dir}")
        items = [
            _render_single_source(source, args.diagrams_dir, dry_run=args.dry_run, log_stream=log_stream)
            for source in sources
        ]
        _emit_results(items, args.diagrams_dir, args.dry_run, output_format)
        sys.stdout.flush()
        return 0
    except SystemExit as exit_signal:
        try:
            sys.stdout.flush()
        except BrokenPipeError:
            _silence_broken_pipe_stdout()
            return 141
        return exit_signal.code if isinstance(exit_signal.code, int) else 2
    except BrokenPipeError:
        _silence_broken_pipe_stdout()
        return 141
    except ValueError as usage_error:
        _emit_error(output_format, "USAGE_ERROR", str(usage_error))
        return 2
    except (OSError, RuntimeError, json.JSONDecodeError) as runtime_error:
        _emit_error(output_format, "RUNTIME_ERROR", str(runtime_error))
        return 1


if __name__ == "__main__":
    sys.exit(main())


# ======== 노트 ========
# 1 생성물 표지
#   설명: 이 문자열이 SVG 루트에 박혀 있어야 "이 스크립트가 만든 파일"로 취급된다.
#   관련: design/diagrams/*.svg
#   개념: 생성물(직접 고치지 않는다)
# 2 센티넬 hex -> CSS 변수
#   설명: .dot에는 #f00001 같은 센티넬 색을 적고, 여기서 var(--diagram-*)로 치환한다.
#   관련: design/diagrams/_common.gv, design/diagrams/*.dot
#   개념: 센티넬 값
# 3 mermaid 기본 팔레트 토큰화
#   설명: mermaid가 렌더한 SVG(시퀀스)의 기본 팔레트를 CSS 변수로 치환한다.
#   관련: design/diagrams/mermaid-theme.json, design/diagrams/07-task-sequence.mmd
# 4 라이트 값 출처
#   설명: 라이트/다크 팔레트 토큰 정의.
# 5 치환 순서와 대소문자
#   설명: 센티넬 표와 mermaid 표를 차례로 치환하고 대문자 hex도 함께 치환한다.
# 6 흰 배경 폴리곤 제거
#   설명: Graphviz가 깔아두는 흰 배경 폴리곤을 지워 투명 배경을 유지한다.
# 7 mermaid 루트 크기 보정
#   설명: viewBox 크기를 width/height 속성으로 복사해 <img> 렌더링 크기를 고정한다.
# 8 외부 연동: mermaid-cli
#   설명: npx로 @mermaid-js/mermaid-cli를 호출하며 실패 시 None으로 돌려준다.
# 9 외부 연동: graphviz dot
#   설명: dot 실행 실패 시 RuntimeError로 즉시 종료한다.
# 10 mermaid 분기
#   설명: DOT에 대응물이 없는 것만 mermaid로 렌더한다.
# 11 mermaid 실패 시 폴백
#   설명: 렌더 실패 시 기존 표지 SVG를 유지하거나 원시 SVG를 토큰화한다.
