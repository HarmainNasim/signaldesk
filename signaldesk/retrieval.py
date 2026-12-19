import json
import re
from hashlib import sha256

from .data import ROOT, db


def corpus():
    files = [
        (p.stem, p.read_text(encoding="utf8"))
        for p in sorted((ROOT / "playbooks").glob("*.md"))
    ]
    return files, sha256(json.dumps(files).encode()).hexdigest()[:16]


def search(query):
    words = re.findall("[a-z0-9]+", query.lower())[:8]
    if not words:
        raise ValueError("Empty query")
    match = " OR ".join(f'"{w}"' for w in words)
    files, version = corpus()
    with db(True) as c:
        if not c.execute("select 1 from corpus where version=?", (version,)).fetchone():
            for t in ["corpus", "sections", "cache"]:
                c.execute(f"DELETE FROM {t}")
            for slug, body in files:
                header, *sections = body.strip().split("\n## ")
                for part in sections:
                    heading, excerpt = part.split("\n", 1)
                    key, title = heading.split(" | ")
                    c.execute(
                        "INSERT INTO sections VALUES (?,?,?,?)",
                        (slug + "#" + key, header.split()[-1], title, excerpt.strip()),
                    )
            c.execute("INSERT INTO corpus VALUES (?)", (version,))
        hit = c.execute(
            "SELECT body FROM cache WHERE version=? AND query=?", (version, match)
        ).fetchone()
        if hit:
            return json.loads(hit[0])
        result = [
            dict(r)
            for r in c.execute(
                "SELECT * FROM sections WHERE sections MATCH ? ORDER BY bm25(sections),id LIMIT 3",
                (match,),
            )
        ]
        c.execute(
            "INSERT INTO cache VALUES(?,?,?)", (version, match, json.dumps(result))
        )
        return result
