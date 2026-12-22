#!/usr/bin/env python3
"""Convert Harrison study outputs (study/questions, study/anki) into app topic data.

Writes src/data/29-harrison.js declaring `const HARRISON_TOPICS = [...]`, one topic per
finished chapter, and src/data/30-harrison-reference.js declaring `const HARRISON_REFERENCE`
(the high-yield notes in study/notes rendered to HTML, split into sections, for the
Reference tab). Each topic carries a `chapter` field (an existing app chapter such as
'Cardiology', or 'General Medicine'); shell.html keeps it when appending to TOPICS.

Re-run after each daily session:  python3 scripts/harrison_to_app.py && npm run check
Content is not rewritten here: question text, options, and explanations are copied
verbatim from the study files, which were themselves written from the source chapter.
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QDIR, ADIR, NDIR = ROOT / "study/questions", ROOT / "study/anki", ROOT / "study/notes"
OUT = ROOT / "src/data/29-harrison.js"
REF_OUT = ROOT / "src/data/30-harrison-reference.js"

# Harrison chapter number -> app chapter. Anything unlisted goes to General Medicine.
CHAPTER_MAP = {
    15: "Cardiology",
    16: "Gastroenterology",
    14: "Neurology", 17: "Neurology", 19: "Neurology", 23: "Neurology", 25: "Neurology", 26: "Neurology", 27: "Neurology", 28: "Neurology", 30: "Neurology", 32: "Neurology", 33: "Neurology", 34: "Neurology", 24: "Neurology", 29: "Neurology", 31: "Neurology",
    39: "Pulmonology", 40: "Pulmonology", 41: "Pulmonology", 42: "Pulmonology", 43: "Cardiology", 44: "Cardiology", 45: "Cardiology",
    47: "Gastroenterology", 49: "Gastroenterology", 51: "Gastroenterology",
    52: "Gastroenterology", 53: "Gastroenterology", 55: "Nephrology", 56: "Nephrology",
    57: "Endocrinology", 58: "Nephrology", 59: "Dermatology", 60: "Dermatology", 61: "Dermatology", 62: "Dermatology", 63: "Dermatology", 65: "Hematology", 66: "Hematology", 67: "Hematology", 69: "Hematology", 70: "Hematology", 74: "Oncology", 75: "Oncology", 79: "Oncology", 80: "Oncology", 81: "Oncology", 82: "Oncology",
    83: "Oncology", 84: "Oncology", 85: "Oncology", 86: "Oncology", 87: "Oncology", 88: "Oncology", 90: "Oncology", 91: "Oncology", 92: "Oncology", 93: "Oncology", 94: "Oncology", 95: "Oncology", 98: "Oncology", 99: "Oncology", 102: "Hematology", 103: "Hematology",
    104: "Hematology", 105: "Hematology", 107: "Hematology", 108: "Hematology", 117: "Hematology", 118: "Hematology", 109: "Hematology", 110: "Hematology", 111: "Hematology", 112: "Hematology",
    113: "Hematology", 114: "Hematology", 116: "Hematology", 120: "Hematology", 121: "Hematology", 122: "Hematology",
    123: "Hematology", 127: "Infectious Diseases", 129: "Infectious Diseases", 130: "Infectious Diseases", 131: "Infectious Diseases", 132: "Infectious Diseases", 133: "Infectious Diseases", 134: "Infectious Diseases",
    37: "Infectious Diseases", 135: "Infectious Diseases", 136: "Infectious Diseases", 137: "Infectious Diseases", 138: "Infectious Diseases", 139: "Infectious Diseases", 140: "Infectious Diseases", 141: "Infectious Diseases", 142: "Infectious Diseases", 143: "Infectious Diseases", 145: "Infectious Diseases", 146: "Infectious Diseases", 147: "Infectious Diseases", 148: "Infectious Diseases", 149: "Infectious Diseases", 151: "Infectious Diseases", 152: "Infectious Diseases", 153: "Infectious Diseases", 156: "Infectious Diseases", 157: "Infectious Diseases", 158: "Infectious Diseases", 160: "Infectious Diseases", 161: "Infectious Diseases", 164: "Infectious Diseases", 165: "Infectious Diseases", 168: "Infectious Diseases", 171: "Infectious Diseases", 177: "Infectious Diseases", 183: "Infectious Diseases",
    187: "Infectious Diseases", 191: "Infectious Diseases", 192: "Infectious Diseases", 194: "Infectious Diseases", 197: "Infectious Diseases", 198: "Infectious Diseases", 199: "Infectious Diseases", 200: "Infectious Diseases", 202: "Infectious Diseases", 203: "Infectious Diseases", 204: "Infectious Diseases", 205: "Infectious Diseases", 206: "Infectious Diseases", 208: "Infectious Diseases", 211: "Infectious Diseases", 214: "Infectious Diseases", 218: "Infectious Diseases", 221: "Infectious Diseases", 222: "Infectious Diseases", 223: "Infectious Diseases", 225: "Infectious Diseases", 227: "Infectious Diseases", 231: "Infectious Diseases", 235: "Infectious Diseases",
    247: "Cardiology", 248: "Cardiology", 251: "Cardiology", 253: "Cardiology", 257: "Cardiology", 259: "Cardiology", 260: "Cardiology", 261: "Cardiology", 262: "Cardiology", 266: "Cardiology", 268: "Cardiology", 269: "Cardiology", 270: "Cardiology", 276: "Cardiology", 280: "Cardiology", 283: "Cardiology", 289: "Cardiology", 293: "Cardiology", 294: "Cardiology", 252: "Cardiology", 256: "Cardiology", 258: "Cardiology", 264: "Cardiology", 265: "Cardiology", 272: "Cardiology", 273: "Cardiology",
    274: "Cardiology", 275: "Cardiology", 281: "Cardiology", 284: "Cardiology", 285: "Cardiology", 286: "Cardiology", 288: "Cardiology", 290: "Cardiology",
    291: "Cardiology", 292: "Cardiology", 298: "Pulmonology", 296: "Pulmonology", 299: "Pulmonology", 300: "Pulmonology", 301: "Pulmonology", 302: "Pulmonology", 308: "Pulmonology", 313: "Pulmonology", 316: "Cardiology", 303: "Pulmonology", 304: "Pulmonology", 305: "Pulmonology", 312: "Pulmonology", 314: "Pulmonology", 315: "Pulmonology", 317: "Cardiology",
    321: "Nephrology", 323: "Nephrology", 327: "Nephrology", 328: "Nephrology", 329: "Nephrology", 331: "Nephrology", 322: "Nephrology", 326: "Nephrology", 330: "Nephrology",
    48: "Gastroenterology", 334: "Gastroenterology", 336: "Gastroenterology", 340: "Gastroenterology", 344: "Gastroenterology", 335: "Gastroenterology", 337: "Gastroenterology", 338: "Gastroenterology", 339: "Gastroenterology", 341: "Gastroenterology", 342: "Gastroenterology",
    347: "Gastroenterology", 348: "Gastroenterology", 349: "Gastroenterology", 350: "Gastroenterology", 351: "Gastroenterology", 352: "Gastroenterology", 353: "Gastroenterology", 354: "Gastroenterology",
    355: "Gastroenterology", 357: "Gastroenterology", 359: "Gastroenterology",
    362: "Allergy & Immunology", 363: "Allergy & Immunology", 364: "Allergy & Immunology",
    368: "Rheumatology", 382: "Rheumatology", 385: "Rheumatology", 387: "Rheumatology", 369: "Rheumatology", 371: "Rheumatology", 372: "Rheumatology", 373: "Rheumatology", 377: "Rheumatology", 379: "Rheumatology", 370: "Rheumatology", 374: "Rheumatology", 375: "Rheumatology", 383: "Rheumatology", 384: "Rheumatology",
    407: "Endocrinology", 408: "Endocrinology", 414: "Endocrinology", 418: "Endocrinology", 426: "Endocrinology", 427: "Endocrinology", 391: "Endocrinology", 392: "Endocrinology", 393: "Endocrinology", 394: "Endocrinology", 395: "Endocrinology", 399: "Endocrinology", 400: "Endocrinology", 403: "Endocrinology", 404: "Endocrinology", 405: "Endocrinology", 396: "Endocrinology", 397: "Endocrinology", 398: "Endocrinology", 415: "Endocrinology", 416: "Endocrinology",
    417: "Endocrinology", 419: "Endocrinology", 422: "Endocrinology", 423: "Endocrinology",
    437: "Neurology", 439: "Neurology", 444: "Neurology", 445: "Neurology", 447: "Neurology", 448: "Neurology", 436: "Neurology", 438: "Neurology", 440: "Neurology",
    441: "Neurology", 442: "Neurology", 446: "Neurology", 455: "Neurology", 458: "Neurology", 459: "Neurology",
    452: "Neurology", 453: "Neurology", 454: "Neurology", 457: "Neurology", 465: "Psychiatry", 468: "Psychiatry", 469: "Emergency Medicine", 472: "Infectious Diseases", 477: "Emergency Medicine", 478: "Emergency Medicine", 491: "General Medicine", 492: "General Medicine", 463: "Psychiatry", 464: "Psychiatry", 467: "Psychiatry", 470: "Emergency Medicine", 489: "Geriatrics",
    20: "Infectious Diseases", 21: "Infectious Diseases", 22: "Infectious Diseases",
}
DEFAULT_CHAPTER = "General Medicine"

Q_RE = re.compile(r"^\*\*(\d+)\.\*\*\s*(.*)")
OPT_RE = re.compile(r"^([A-E])\.\s+(.*)")
ANS_RE = re.compile(r"^\*\*(\d+)\.\s*([A-E])\*\*\s*[—-]\s*(.*)")


def parse_questions(path):
    text = path.read_text()
    if "## Answers" not in text:
        sys.exit(f"{path}: no '## Answers' section")
    body, answers = text.split("## Answers", 1)

    qs, cur = {}, None
    for line in body.splitlines():
        line = line.strip()
        m = Q_RE.match(line)
        if m:
            cur = int(m.group(1))
            qs[cur] = {"q": m.group(2).strip(), "options": []}
            continue
        if cur is None or not line:
            continue
        m = OPT_RE.match(line)
        if m:
            qs[cur]["options"].append(m.group(2).strip())
        elif not qs[cur]["options"]:
            qs[cur]["q"] += " " + line  # multi-line stem

    ans, cur = {}, None
    for line in answers.splitlines():
        line = line.strip()
        m = ANS_RE.match(line)
        if m:
            cur = int(m.group(1))
            ans[cur] = {"letter": m.group(2), "main": m.group(3).strip(), "wrong": [], "src": ""}
            continue
        if cur is None or not line:
            continue
        if line.startswith("Source:"):
            ans[cur]["src"] = line
        elif line.startswith("- "):
            ans[cur]["wrong"].append(line[2:].strip())
        else:
            ans[cur]["main"] += " " + line

    items = []
    for n in sorted(qs):
        q, a = qs[n], ans.get(n)
        if a is None:
            sys.exit(f"{path}: question {n} has no answer")
        if len(q["options"]) != 5:
            sys.exit(f"{path}: question {n} has {len(q['options'])} options")
        explain = " ".join([a["main"]] + [f"({w})" for w in a["wrong"]] + ([a["src"]] if a["src"] else []))
        items.append({"q": q["q"], "options": q["options"], "answer": "ABCDE".index(a["letter"]), "explain": explain})
    if set(ans) - set(qs):
        sys.exit(f"{path}: answers without questions: {sorted(set(ans) - set(qs))}")
    return items


def parse_cards(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    return [{"front": r["Front"].strip(), "back": r["Back"].strip()} for r in rows if r.get("Front")]


def chapter_title(num):
    p = NDIR / f"ch_{num:04d}.md"
    first = p.read_text().splitlines()[0] if p.exists() else ""
    m = re.match(r"#\s*Ch\s*\d+\s*[—-]\s*(.+?)(\s*\(.*\))?$", first)
    return m.group(1).strip() if m else f"Chapter {num}"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main():
    topics = []
    for qp in sorted(QDIR.glob("ch_*.md")):
        num = int(qp.stem.split("_")[1])
        ap = ADIR / f"ch_{num:04d}.csv"
        if not ap.exists():
            sys.exit(f"missing {ap}")
        title = chapter_title(num)
        topics.append({
            "id": f"harrison-ch{num:04d}-{slug(title)}",
            "name": f"{title} (Harrison Ch {num})",
            "blurb": f"Step 2 CK review of Harrison's 22e Chapter {num}: {title}.",
            "chapter": CHAPTER_MAP.get(num, DEFAULT_CHAPTER),
            "flashcards": parse_cards(ap),
            "quiz": parse_questions(qp),
        })

    lines = [
        "// Harrison's Principles of Internal Medicine, 22e — Step 2 CK review, one topic per chapter.",
        "// GENERATED by scripts/harrison_to_app.py from study/questions and study/anki — do not hand-edit;",
        "// fix the study files and re-run. Each topic's `chapter` field is kept by shell.html.",
        "const HARRISON_TOPICS = [",
    ]
    for t in topics:
        lines.append(json.dumps(t, ensure_ascii=False, indent=1) + ",")
    lines.append("];")
    OUT.write_text("\n".join(lines) + "\n")
    nq = sum(len(t["quiz"]) for t in topics)
    nc = sum(len(t["flashcards"]) for t in topics)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(topics)} topics, {nq} questions, {nc} flashcards")
    for t in topics:
        dist = [sum(1 for q in t["quiz"] if q["answer"] == i) for i in range(5)]
        print(f"  {t['id']} [{t['chapter']}] q={len(t['quiz'])} cards={len(t['flashcards'])} answer A-E={dist}")
    build_reference(topics)


# ---------- High-yield reference (study/notes -> HTML sections) ----------
# A deliberately small Markdown subset: ## / ### headings, nested "-" lists, numbered
# lists, pipe tables, paragraphs, **bold**, *italic*, `code`. Everything is HTML-escaped
# first, so note text can never inject markup into the app.
import html as _html

LIST_RE = re.compile(r"^(\s*)(?:[-*]|\d+\.)\s+(.*)$")
REFS_RE = re.compile(r"\b(?:Tables?|Figs?\.?|Figures?)\s+\d+-\d+(?:\s*(?:,|and|/|to|-|–|\.\.)\s*\d+(?:-\d+)?)*", re.I)


def md_inline(t):
    t = _html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"\[verify([^\]]*)\]", lambda m: '<span class="hv-verify">verify' + m.group(1) + "</span>", t)
    return t


def md_block(lines):
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("### "):
            out.append("<h4>" + md_inline(ln[4:].strip()) + "</h4>")
            i += 1
        elif ln.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            body = [c for c in cells if not all(re.fullmatch(r":?-{2,}:?", x) for x in c if x)]
            h = '<div class="hv-table"><table><thead><tr>' + "".join("<th>" + md_inline(c) + "</th>" for c in body[0]) + "</tr></thead><tbody>"
            for r in body[1:]:
                h += "<tr>" + "".join("<td>" + md_inline(c) + "</td>" for c in r) + "</tr>"
            out.append(h + "</tbody></table></div>")
        elif LIST_RE.match(ln):
            html, stack = "", []
            while i < len(lines) and (LIST_RE.match(lines[i]) or (lines[i].strip() and lines[i].startswith("  ") and stack)):
                m = LIST_RE.match(lines[i])
                if not m:  # continuation line of the previous item
                    html += " " + md_inline(lines[i].strip())
                    i += 1
                    continue
                ind = len(m.group(1).expandtabs(4))
                tag = "ol" if re.match(r"\s*\d+\.", lines[i]) else "ul"
                if not stack or ind > stack[-1][0]:
                    html += "<" + tag + ">"
                    stack.append((ind, tag))
                else:
                    while stack and ind < stack[-1][0]:
                        html += "</li></" + stack.pop()[1] + ">"
                    html += "</li>"
                html += "<li>" + md_inline(m.group(2))
                i += 1
            while stack:
                html += "</li></" + stack.pop()[1] + ">"
            out.append(html)
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not (lines[i].startswith("#") or lines[i].lstrip().startswith("|") or LIST_RE.match(lines[i])):
                para.append(lines[i].strip())
                i += 1
            out.append("<p>" + md_inline(" ".join(para)) + "</p>")
    return "\n".join(out)


def plain(t):
    return re.sub(r"\s+", " ", re.sub(r"[*`|#]", " ", t)).strip()


def build_reference(topics):
    by_num = {int(t["id"][11:15]): t for t in topics}
    ref = []
    for np_ in sorted(NDIR.glob("ch_*.md")):
        num = int(np_.stem.split("_")[1])
        lines = np_.read_text().splitlines()
        title = chapter_title(num)
        sections, cur = [], {"title": "Overview", "lines": []}
        for ln in lines[1:]:
            if ln.startswith("## "):
                if cur["lines"] and any(x.strip() for x in cur["lines"]):
                    sections.append(cur)
                cur = {"title": ln[3:].strip(), "lines": []}
            else:
                cur["lines"].append(ln)
        if any(x.strip() for x in cur["lines"]):
            sections.append(cur)
        out_secs = []
        for k, s in enumerate(sections):
            raw = "\n".join(s["lines"])
            title_txt = s["title"]
            verify = bool(re.match(r"\[verify", title_txt, re.I))
            out_secs.append({
                "id": f"s{k}",
                "title": md_inline(title_txt),
                "html": md_block(s["lines"]),
                "text": plain(title_txt + " " + raw).lower(),
                "hasTable": any(l.lstrip().startswith("|") for l in s["lines"]),
                "refs": sorted(set(m.group(0) for m in REFS_RE.finditer(title_txt + " " + raw))),
                "verify": verify,
            })
        t = by_num.get(num)
        ref.append({
            "num": num,
            "title": title,
            "chapter": CHAPTER_MAP.get(num, DEFAULT_CHAPTER),
            "tid": t["id"] if t else None,
            "sections": out_secs,
        })
    lines = [
        "// Harrison's 22e high-yield reference: study/notes/ch_NNNN.md rendered to HTML sections.",
        "// GENERATED by scripts/harrison_to_app.py — do not hand-edit; fix the notes and re-run.",
        "// Tables are the condensed summary tables written in the notes (not reproductions of the book).",
        "const HARRISON_REFERENCE = [",
    ]
    for r in ref:
        lines.append(json.dumps(r, ensure_ascii=False) + ",")
    lines.append("];")
    REF_OUT.write_text("\n".join(lines) + "\n")
    ns = sum(len(r["sections"]) for r in ref)
    nt = sum(1 for r in ref for s in r["sections"] if s["hasTable"])
    print(f"wrote {REF_OUT.relative_to(ROOT)}: {len(ref)} chapters, {ns} sections, {nt} with tables")


if __name__ == "__main__":
    main()
