#!/usr/bin/env python3
"""Tokenize saved HTML pages and group tokens by lemmas.

- Extracts visible text from HTML
- Tokenizes into Russian words
- Removes stopwords, numerals, and function words
- Writes tokens.txt and lemmas.txt
- Writes per-page tokens and lemmas files
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable, List, Set

import pymorphy2

RUS_WORD_RE = re.compile(r"[А-Яа-яЁё]+")

STOPWORDS: Set[str] = {
    "и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то", "все", "она",
    "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за", "бы", "по", "только", "ее",
    "мне", "было", "вот", "от", "меня", "еще", "нет", "о", "из", "ему", "теперь", "когда", "даже",
    "ну", "вдруг", "ли", "если", "уже", "или", "ни", "быть", "был", "него", "до", "вас", "нибудь",
    "опять", "уж", "вам", "ведь", "там", "потом", "себя", "ничего", "ей", "может", "они", "тут",
    "где", "есть", "надо", "ней", "для", "мы", "тебя", "их", "чем", "была", "сам", "чтоб", "без",
    "будто", "чего", "раз", "тоже", "себе", "под", "будет", "ж", "тогда", "кто", "этот", "того",
    "потому", "этого", "какой", "совсем", "ним", "здесь", "этом", "один", "почти", "мой", "тем",
    "чтобы", "нее", "сейчас", "были", "куда", "зачем", "всех", "никогда", "можно", "при", "наконец",
    "два", "об", "другой", "хоть", "после", "над", "больше", "тот", "через", "эти", "нас", "про",
    "всего", "них", "какая", "много", "разве", "три", "эту", "моя", "впрочем", "хорошо", "свою",
    "этой", "перед", "иногда", "лучше", "чуть", "том", "нельзя", "такой", "им", "более", "всегда",
    "конечно", "всю", "между",
    # extra common function words
    "либо", "или", "ни", "не", "да", "нет", "пусть", "пускай", "давай", "будь", "разве", "ли", "же",
    "то", "это", "эти", "эта", "этот", "этого", "этому", "этим", "этой", "этом", "этими", "эту",
}

FILTER_POS = {"CONJ", "PREP", "PRCL", "INTJ", "NUMR"}


class HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._chunks: List[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._chunks.append(data)

    def get_text(self) -> str:
        return " ".join(self._chunks)


def extract_text(html: str) -> str:
    parser = HTMLTextExtractor()
    parser.feed(html)
    return parser.get_text()


def iter_html_files(input_dir: Path) -> Iterable[Path]:
    for path in sorted(input_dir.iterdir()):
        if path.is_file():
            yield path


def extract_tokens_from_bytes(data: bytes) -> Set[str]:
    text = data.decode("utf-8", errors="ignore")
    visible = extract_text(text)
    return {token.lower() for token in RUS_WORD_RE.findall(visible)}


def analyze_token(
    morph: pymorphy2.MorphAnalyzer,
    cache: dict[str, tuple[str, str | None]],
    token: str,
) -> tuple[str, str | None]:
    if token in cache:
        return cache[token]
    parse = morph.parse(token)[0]
    lemma = parse.normal_form or token
    pos = parse.tag.POS
    cache[token] = (lemma, pos)
    return lemma, pos


def filter_and_group_tokens(
    raw_tokens: Set[str],
    morph: pymorphy2.MorphAnalyzer,
    cache: dict[str, tuple[str, str | None]],
) -> tuple[list[str], dict[str, list[str]]]:
    final_tokens: List[str] = []
    lemma_map: dict[str, Set[str]] = defaultdict(set)

    for token in sorted(raw_tokens):
        if len(token) < 2:
            continue
        if token in STOPWORDS:
            continue
        lemma, pos = analyze_token(morph, cache, token)
        if pos in FILTER_POS:
            continue
        final_tokens.append(token)
        lemma_map[lemma].add(token)

    lemma_to_tokens: dict[str, list[str]] = {}
    for lemma, tokens in lemma_map.items():
        lemma_to_tokens[lemma] = sorted(tokens)

    return final_tokens, lemma_to_tokens


def write_tokens(tokens: List[str], output_path: Path) -> None:
    output_path.write_text("\n".join(tokens) + ("\n" if tokens else ""), encoding="utf-8")


def write_lemmas(lemma_map: dict[str, list[str]], output_path: Path) -> None:
    lines: List[str] = []
    for lemma in sorted(lemma_map.keys()):
        tokens = lemma_map[lemma]
        line = " ".join([lemma] + tokens)
        lines.append(line)
    output_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Tokenize HTML pages and group tokens by lemmas")
    parser.add_argument("--input-dir", type=str, default="dump", help="Directory with HTML files")
    parser.add_argument("--tokens", type=str, default="tokens.txt", help="Output tokens file")
    parser.add_argument(
        "--lemmas",
        type=str,
        default="lemmatized_tokens.txt",
        help="Output lemmas file",
    )
    parser.add_argument(
        "--per-page-tokens-dir",
        type=str,
        default="tokens_by_page",
        help="Directory for per-page tokens (one file per page)",
    )
    parser.add_argument(
        "--per-page-lemmas-dir",
        type=str,
        default="lemmas_by_page",
        help="Directory for per-page lemmas (one file per page)",
    )

    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    if not input_dir.exists() or not input_dir.is_dir():
        print(f"Input directory not found: {input_dir}", file=sys.stderr)
        return 2

    per_page_tokens_dir = Path(args.per_page_tokens_dir)
    per_page_lemmas_dir = Path(args.per_page_lemmas_dir)
    per_page_tokens_dir.mkdir(parents=True, exist_ok=True)
    per_page_lemmas_dir.mkdir(parents=True, exist_ok=True)

    morph = pymorphy2.MorphAnalyzer()
    cache: dict[str, tuple[str, str | None]] = {}

    global_raw_tokens: Set[str] = set()

    for path in iter_html_files(input_dir):
        try:
            data = path.read_bytes()
        except OSError:
            continue

        raw_tokens = extract_tokens_from_bytes(data)
        global_raw_tokens.update(raw_tokens)

        page_tokens, page_lemma_map = filter_and_group_tokens(raw_tokens, morph, cache)

        write_tokens(page_tokens, per_page_tokens_dir / path.name)
        write_lemmas(page_lemma_map, per_page_lemmas_dir / path.name)

    tokens, lemma_map = filter_and_group_tokens(global_raw_tokens, morph, cache)

    write_tokens(tokens, Path(args.tokens))
    write_lemmas(lemma_map, Path(args.lemmas))

    print(f"Tokens: {len(tokens)}")
    print(f"Lemmas: {len(lemma_map)}")
    print(f"Wrote {args.tokens} and {args.lemmas}")
    print(f"Per-page tokens: {per_page_tokens_dir}")
    print(f"Per-page lemmas: {per_page_lemmas_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
