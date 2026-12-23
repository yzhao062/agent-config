from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


ENTRY_RE = re.compile(
    r"@(?P<kind>\w+)\s*\{\s*(?P<key>[^,]+),(?P<body>.*?)(?=^@\w+\s*\{|\Z)",
    re.S | re.M,
)
CITE_RE = re.compile(
    r"\\[A-Za-z]*cite[A-Za-z]*\*?(?:\[[^\]]*\]){0,2}\{(?P<keys>[^}]*)\}",
    re.S,
)
BIB_RE = re.compile(
    r"\\(bibliography|addbibresource)\b\s*(?:\[([^\]]*)\]\s*)?\{([^}]*)\}"
)
# Match escaped characters before treating % as a comment. Consume example
# text as one token so a literal \fi or \end{document} cannot change scope.
TEX_TOKENS = re.compile(
    r"(?P<ignore>%[^\n]*|\\[\\%{}]|"
    r"\\(?:url|nolinkurl|path|href)\b\s*(?:\[[^\]\n]*\]\s*)?\{[^{}\n]*\}|"
    r"\\verb\b\*?(?P<delimiter>[^\n])[^\n]*?(?P=delimiter)|"
    r"\\begin\s*\{(?P<env>verbatim\*?|lstlisting|comment)\}.*?\\end\s*\{(?P=env)\}|"
    r"\\(?:newif\s*|let\s*\\(?:csname\b[^\n\\]*\\endcsname|[A-Za-z@]+)\s*=?\s*)\\[A-Za-z@]+)"
    r"|(?P<end>\\end\s*\{document\})"
    r"|(?P<test>(?:\\unless\s*)?\\(?:ifx\s*\\[A-Za-z@]+|ifdefined)\s*\\[A-Za-z@]+)"
    r"|(?P<unless>\\unless\s*)?\\(?P<branch>if(?:true|false|cat|num|dim|odd|[vhm]mode|inner|void|[hv]box|x|eof|"
    r"case|defined|csname|fontchar|pdf|luatex|xetex|pdftex)?|else|fi)(?![A-Za-z@])"
    r"|\\(?P<custom>if[A-Za-z@]+)",
    re.S,
)
BRACED_ARGUMENT = re.compile(r"\s*\{")
SKIP_DIRS = {".git", ".agent-config", ".idea", "__pycache__", "node_modules"}


@dataclass
class CitationUse:
    key: str
    path: Path
    line: int


def find_project_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / ".git").exists():
            return candidate
    return start


def resolve_user_path(raw_path: str, current_dir: Path, project_root: Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path
    current_candidate = current_dir / path
    if current_candidate.exists():
        return current_candidate
    return project_root / path


def collect_nearby_bibs(path: Path, project_root: Path) -> list[Path]:
    bibs: list[Path] = []
    for candidate in (path.parent.resolve(), *path.parent.resolve().parents):
        bibs.extend(sorted(candidate.glob("*.bib")))
        if candidate == project_root:
            break
    return bibs


def collect_bibs_under(root: Path) -> list[Path]:
    bibs: list[Path] = []
    for path in root.rglob("*.bib"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        bibs.append(path)
    return sorted(bibs)


def load_bib_index(bib_paths: list[Path]) -> dict[str, list[Path]]:
    index: dict[str, list[Path]] = {}
    seen_paths: set[Path] = set()
    for bib_path in bib_paths:
        resolved = bib_path.resolve()
        if resolved in seen_paths or not resolved.exists():
            continue
        seen_paths.add(resolved)
        text = resolved.read_text(encoding="utf-8", errors="ignore")
        for match in ENTRY_RE.finditer(text):
            key = match.group("key").strip()
            index.setdefault(key, []).append(resolved)
    return index


def sanitize_tex(text: str) -> str:
    """Keep line numbers and both arms of conditionals whose value is unknown."""
    active = True
    branches = []
    depth = 0
    skipped_branch = False
    declared_flags = set()
    result = []
    start = 0
    for token in TEX_TOKENS.finditer(text):
        preceding = text[start:token.start()]
        result.append(preceding if active else "\n" * preceding.count("\n"))
        # Neither a definition nor an uncertain early end can truncate the scan.
        for brace in re.findall(r"[{}]", preceding):
            depth += 1 if brace == "{" else -1
            if branches and branches[-1][2] is not None and depth < branches[-1][2]:
                raise ValueError("literal conditional leaves its group; check the compiled document")
        if active and token["end"] and depth == 0 and all(level is not None for _, _, level in branches):
            break
        skipped_branch |= not active
        if active and token[0].startswith(r"\newif"):
            declared_flags.add(token[0].rsplit("\\", 1)[1])
        branch = "if" if token["test"] else token["branch"]
        if token["unless"] and branch in ("iftrue", "iffalse"):
            branch = "iffalse" if branch == "iftrue" else "iftrue"
        if token["custom"] and token["custom"] != "iff":  # \iff is a math symbol
            # Package flags can be defined in another file. Braced calls such
            # as \ifstrequal are macros and do not consume an \else or \fi.
            if token["custom"] not in declared_flags and BRACED_ARGUMENT.match(text, token.end()):
                result.append(token[0] if active else " ")
                start = token.end()
                continue
            branch = token["custom"]
        if branch and branch.startswith("if"):
            level = depth if branch in ("iftrue", "iffalse") else None
            branches.append((active, active and branch != "iftrue", level))
            active = active and branch != "iffalse"
        elif branch in ("else", "fi") and branches:
            outer, alternate, level = branches[-1]
            if level is not None and depth != level:
                raise ValueError("literal conditional crosses a group; check the compiled document")
            if branch == "fi":
                branches.pop()
                active = outer
            else:
                active = alternate
        elif branch in ("else", "fi") and skipped_branch:
            raise ValueError("ambiguous conditional after a hidden branch; check the compiled document")
        result.append(" " + "\n" * token.group().count("\n"))
        start = token.end()
    else:
        if not active:
            raise ValueError("unclosed hidden conditional; cannot tell which citations are live")
        result.append(text[start:])
    return "".join(result)


def declared_bibs(path: Path, text: str) -> list[Path]:
    bibs = []
    if re.search(r"\\(?:newrefsection\b|begin\s*\{refsection\}|bibliography(?!style\b)[A-Za-z]+\s*\{)", text):
        raise ValueError(f"{path}: check each bibliography scope separately with --bib.")
    for command, options, value in BIB_RE.findall(text):
        opts = options.lower()
        if command == "addbibresource" and (
            re.search(r"\bglob\b(?!\s*=\s*false\b)", opts)
            or re.search(r"\blocation\s*=\s*remote\b", opts)
        ):
            raise ValueError(f"{path}: cannot resolve {value!r} ({options!r}). Supply --bib for each active file.")
        for name in value.split(",") if command == "bibliography" else [value]:
            name = name.strip()
            if (
                not name
                or any(c in name for c in "\\{")
                or (command == "addbibresource" and ("://" in name or any(c in name for c in "*?")))
            ):
                raise ValueError(f"{path}: cannot resolve {value!r}. Supply --bib for each active file.")
            if command == "bibliography" and not name.endswith(".bib"):
                name += ".bib"
            bibs.append((path.parent / name).resolve())
    if bibs and re.search(r"\\documentclass\s*(?:\[[^\]]*\]\s*)?\{subfiles\}", text):
        raise ValueError(f"{path}: specify the compilation target's active files with --bib.")
    return bibs


def extract_citations(path: Path, text: str) -> list[CitationUse]:
    hits: list[CitationUse] = []
    for match in CITE_RE.finditer(text):
        keys = [part.strip() for part in match.group("keys").split(",")]
        line = text.count("\n", 0, match.start()) + 1
        for key in keys:
            if not key or key == "*":
                continue
            hits.append(CitationUse(key=key, path=path, line=line))
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check that cite keys used in source files resolve in local .bib files."
    )
    parser.add_argument(
        "--bib",
        action="append",
        default=[],
        help="Override declarations with an explicit .bib file. Repeat for each active file.",
    )
    parser.add_argument(
        "--bib-root",
        action="append",
        default=[],
        help="Override declarations with a recursive discovery scan. May be repeated.",
    )
    parser.add_argument(
        "files",
        nargs="+",
        help="The submission entry point and any cited sections to inspect.",
    )
    args = parser.parse_args()

    current_dir = Path.cwd().resolve()
    project_root = find_project_root(current_dir)

    explicit = bool(args.bib or args.bib_root)
    resolved_files: list[Path] = []
    declared: dict[Path, list[Path]] = {}
    all_hits: list[CitationUse] = []
    for raw_path in args.files:
        path = resolve_user_path(raw_path, current_dir, project_root)
        if not path.is_file():
            print(f"Missing file: {raw_path}", file=sys.stderr)
            sys.exit(2)
        resolved_files.append(path)
        text = path.read_text(encoding="utf-8", errors="ignore")
        if path.suffix.lower() in {".tex", ".ltx"}:
            try:
                text = sanitize_tex(text)
            except ValueError as exc:
                parser.error(f"{path}: {exc}")
        all_hits.extend(extract_citations(path, text))
        if not explicit:
            try:
                bibs = declared_bibs(path, text)
            except ValueError as exc:
                parser.error(str(exc))
            if bibs:
                declared[path] = bibs

    bib_paths: list[Path] = []
    for raw_bib in args.bib:
        bib_paths.append(resolve_user_path(raw_bib, current_dir, project_root).resolve())
    for raw_root in args.bib_root:
        bib_root = resolve_user_path(raw_root, current_dir, project_root)
        if not bib_root.is_dir():
            parser.error(f"Missing bibliography directory: {bib_root}")
        bib_paths.extend(collect_bibs_under(bib_root))

    if declared:
        bib_paths = list(dict.fromkeys(bib for paths in declared.values() for bib in paths))
    elif not explicit:
        for path in resolved_files:
            bib_paths.extend(collect_nearby_bibs(path, project_root))
        if not bib_paths:
            bib_paths.extend(collect_bibs_under(project_root))

    for path in bib_paths:
        if not path.is_file():
            parser.error(f"Missing bibliography file: {path}")

    declared_sets = {frozenset(paths) for paths in declared.values()}
    if len(declared_sets) > 1:
        if any(hit.path not in declared for hit in all_hits):
            parser.error("Multiple source bibliographies. Check each entry point with its sections separately.")
        indexes = {path: load_bib_index(paths) for path, paths in declared.items()}
        unresolved = [hit for hit in all_hits if hit.key not in indexes[hit.path]]
    else:
        bib_index = load_bib_index(bib_paths)
        unresolved = [hit for hit in all_hits if hit.key not in bib_index]

    if args.bib_root or (not declared and not explicit):
        print("Discovery only. Check the submission entry point or pass each active file with --bib.")
    elif declared:
        print("Declared bibliographies:", ", ".join(str(p) for p in bib_paths))
    else:
        print("Explicit bibliographies:", ", ".join(str(p) for p in bib_paths))
    print(
        f"Checked {len(all_hits)} citation uses across {len(resolved_files)} file(s) "
        f"against {len(set(bib_paths))} bib file(s)."
    )
    if not unresolved:
        print("All cite keys resolved in the checked bibliography files.")
        return

    print("Unresolved cite keys:")
    for hit in unresolved:
        try:
            rel = hit.path.resolve().relative_to(project_root).as_posix()
        except ValueError:
            rel = hit.path.resolve().as_posix()
        print(f"- {rel}:{hit.line} -> {hit.key}")
    sys.exit(1)


if __name__ == "__main__":
    main()
