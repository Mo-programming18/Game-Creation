"""Check this skill: frontmatter, file references, orphans, duplicated text.

python validate_skill.py [skill-folder]
"""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent).resolve()
errors = []
docs = {p: p.read_text(encoding="utf-8") for p in root.rglob("*.md")}
main = root / "SKILL.md"

head = re.match(r"---\n(.*?)\n---\n", docs.get(main, ""), re.S)
if not head:
    sys.exit("SKILL.md with frontmatter is missing")
name = re.search(r"^name:\s*(.+)$", head[1], re.M)
desc = re.search(r"^description:\s*(.+)$", head[1], re.M)
if not name or name[1].strip() != root.name:
    errors.append(f"name must equal the folder name '{root.name}'")
if not desc or len(desc[1]) > 1024 or re.search(r"[<>]", desc[1]):
    errors.append("description is missing, over 1024 characters, or has angle brackets")
elif ": " in desc[1] and desc[1][0] not in "\"'":
    errors.append("description contains ': ' and needs quotes to be valid YAML")
version = re.search(r"^\s+version:\s*[\"']?([\d.]+)", head[1], re.M)
log = root / "CHANGELOG.md"
if log.exists():
    top = re.search(r"v(\d+\.\d+\.\d+)", docs[log])
    if not version or not top or version[1] != top[1]:
        errors.append("version in SKILL.md differs from the newest CHANGELOG entry")
if len(docs[main].splitlines()) > 500:
    errors.append("SKILL.md is over 500 lines")

# Any backticked path to a file of ours must exist, from the root or beside the document.
linked = {main}
count = 0
for doc, text in docs.items():
    for ref in re.findall(r"(?<![\w/.-])((?:[\w-]+/)*[\w-]+\.(?:md|py|mjs))\b", text):
        hits = [c for c in (root / ref, doc.parent / ref) if c.is_file()]
        if hits:
            count += 1
            linked.add(hits[0].resolve())
        elif ref.endswith(".md") and not ref.endswith("NAME.md") or ref.startswith("scripts/"):
            errors.append(f"{doc.relative_to(root)}: broken reference {ref}")
for p in root.rglob("*"):
    if p.suffix in (".md", ".py", ".mjs") and "__pycache__" not in p.parts and p.resolve() not in linked:
        errors.append(f"orphan, nothing points to it: {p.relative_to(root)}")

seen = {}
for doc, text in docs.items():
    for line in text.splitlines():
        key = re.sub(r"\W+", " ", line).strip().lower()
        if len(key) < 60:
            continue
        if key in seen and seen[key] != doc:
            errors.append(f"duplicate text in {seen[key].name} and {doc.name}: {key[:60]}")
        seen.setdefault(key, doc)

print(f"{len(docs)} documents, {count} references checked")
print("\n".join(errors) or "OK")
sys.exit(bool(errors))
