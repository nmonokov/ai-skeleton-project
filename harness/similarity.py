"""Finding documents about the same thing.

The method: a text becomes the set of its word stems (the first six letters, without a plural s and common words), and two texts are
as similar as the share of the smaller set that the other one contains. Words are not weighted and synonyms are not
known; the terms a page `owns` are what makes a differently worded question find it.
"""

import re

import documents

NEAR_DUPLICATE = 0.6
RELATED = 0.3
SHINGLE = 4
COPIED_SHARE = 0.6
COMMON = set("""a an and are as at be but by can do does for from has have how if in into is it its no not of on or our
    so than that the their then there this to was we what when where which who why will with you your""".split())


def stems(text):
    words = re.findall(r"[^\W_]+", text.lower())
    return {_singular(word)[:6] for word in words if word not in COMMON and len(word) > 1}


def _singular(word):
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def similarity(first, second):
    if not first or not second:
        return 0.0
    return len(first & second) / min(len(first), len(second))


def page_label(title, summary, owns):
    return stems(" ".join([title, summary, *owns]))


def similar_page(pages, title, summary, owns):
    """(page, share) of the closest page if it is a near-duplicate, else None."""
    label = page_label(title, summary, owns)
    scored = [(similarity(label, page_label(page.get("title"), page.get("summary"), page.get("owns"))), page)
              for page in pages]
    share, page = max(scored, key=lambda pair: pair[0], default=(0, None))
    return (page, share) if share >= NEAR_DUPLICATE else None


def owner_of_part(pages, title, owns):
    """(page, its term, the new term or title that contains every word of it) or None. The pages are of one domain."""
    for page in pages:
        for term in page.get("owns"):
            for name in (*owns, title):
                if stems(term) and stems(term) <= stems(name):
                    return page, term, name
    return None


def similar_issues(issues, title, problem):
    label = stems(f"{title} {problem}")
    scored = [(similarity(label, stems(f"{issue.get('title')} {issue.section('Problem') or ''}")), issue)
              for issue in issues]
    return [issue for share, issue in sorted(scored, key=lambda pair: -pair[0]) if share >= NEAR_DUPLICATE][:5]


def rank(found, fact):
    """[(share, document)] of pages or discovery documents, best first. A word found only in the text counts half."""
    wanted = stems(fact)
    if not wanted:
        return []
    scored = []
    for page in found:
        if any(stems(term) and stems(term) <= wanted for term in page.get("owns")):
            scored.append((1.0, page))
            continue
        label = page_label(page.get("title"), page.get("summary"), page.get("owns"))
        in_label = wanted & label
        in_body = (wanted - label) & stems(page.body())
        scored.append(((len(in_label) + len(in_body) / 2) / len(wanted), page))
    return [pair for pair in sorted(scored, key=lambda pair: -pair[0]) if pair[0] >= RELATED]


def paragraphs(text, minimum):
    """[(line number, words)] of prose paragraphs with at least `minimum` words."""
    result = []
    words = []
    start = 0
    for number, line in enumerate(documents.prose(text).split("\n") + [""], 1):
        is_break = not line.strip() or line.startswith("#") or documents.list_items(line)
        if is_break and words:
            if len(words) >= minimum:
                result.append((start, words))
            words = []
        if line.strip() and not line.startswith(("#", "|")):
            if not words:
                start = number
            words += re.findall(r"[^\W_]+", line.lower())
    return result


def copied(texts, minimum):
    """[(path, line, other path, other line)]: paragraphs of different files that share most of their word runs."""
    seen = {}
    found = {}
    for path, text in sorted(texts.items()):
        for line, words in paragraphs(text, minimum):
            runs = {tuple(words[i:i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}
            place = (path, line, len(runs))
            shared = {}
            for run in runs:
                places = seen.setdefault(run, set())
                for other in places:
                    if other[0] != path:
                        shared[other] = shared.get(other, 0) + 1
                places.add(place)
            for other, count in shared.items():
                if count / min(len(runs), other[2]) >= COPIED_SHARE:
                    found.setdefault((path, line, other[0]), other[1])
    return [(path, line, other, other_line) for (path, line, other), other_line in found.items()]
