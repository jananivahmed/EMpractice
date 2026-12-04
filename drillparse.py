"""Parse a content/<topic>.md file into drill parts (shared by the email and the web page)."""
import re


def split_answer(line):
    """'1. Question? (Answer.)' -> ('1. Question?', 'Answer.'). Uses the last balanced parenthetical."""
    line = line.rstrip()
    if not line.endswith(")"):
        return line, None
    depth = 0
    for i in range(len(line) - 1, -1, -1):
        if line[i] == ")":
            depth += 1
        elif line[i] == "(":
            depth -= 1
            if depth == 0:
                return line[:i].rstrip(), line[i + 1:-1].strip()
    return line, None


def sections(md):
    """-> (head, {heading: body}) preserving order; heading is the text after '## '."""
    head, *rest = re.split(r"\n(?=## )", md)
    out = []
    for s in rest:
        title, _, body = s[3:].partition("\n")
        out.append((title.strip(), body.strip("\n")))
    return head, out


def parse_case(body):
    """-> list of blocks {intro: [markdown lines], items: [{n, q, a}]}"""
    blocks, cur = [], None
    for line in body.split("\n"):
        if not line.strip():
            continue
        m = re.match(r"^(\d+)\. (.*)$", line)
        if m:
            if cur is None:
                cur = {"intro": [], "items": []}
                blocks.append(cur)
            q, a = split_answer(m.group(2))
            cur["items"].append({"n": int(m.group(1)), "q": q, "a": a or "(no answer recorded)"})
        else:
            if cur is None or cur["items"]:
                cur = {"intro": [], "items": []}
                blocks.append(cur)
            cur["intro"].append(line)
    return blocks
