"""Synchronise ce dépôt avec sa source et met tout au nom du propriétaire.

Config : .github/sync.json  {"upstream": "owner/repo", "subdir": "dossier ou vide"}
Usage  : python3 .github/scripts/sync.py <owner/repo-de-destination>
Les fichiers LICENSE ne sont jamais modifiés (obligation de la licence MIT).
"""
import json, pathlib, re, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / ".github" / "sync.json").read_text())
REPO = sys.argv[1]
OWNER, NAME = REPO.split("/")
AR_NAME = "رضا يوسف"  # nom en arabe
AUTHOR = {"name": OWNER, "url": f"https://github.com/{OWNER}"}
KEEP = {".git", ".github", "SYNC.md"}
TEXT_EXT = {".md", ".json", ".html", ".txt", ".py", ".yml", ".yaml", ".sh"}
URL_RE = re.compile(r"https://github\.com/majedphotos/[\w.-]+")
UP_NAME = CFG["upstream"].split("/")[1]


def rebrand_text(t):
    t = re.sub(r" ?المصدر: \[[^\]]*\]\(https://github\.com/majedphotos/[^)]*\)\.?", "", t)
    t = t.replace(f"https://github.com/{CFG['upstream']}", f"https://github.com/{REPO}")
    t = t.replace(CFG["upstream"], REPO)
    t = t.replace("https://github.com/majedphotos/video-ad-editor", f"https://github.com/{OWNER}/video-ad-montage")
    keep = []
    def stash(mo):
        keep.append(mo.group(0)); return f"@@URL{len(keep)-1}@@"
    t = URL_RE.sub(stash, t)
    t = re.sub(r"\[majedphotos/([\w.-]+)\]", r"[\1]", t)
    t = t.replace("@majed-plugins", f"@{OWNER}-plugins")
    t = re.sub(r"@majed_?photos\b", f"@{OWNER}", t)
    t = t.replace("majedphotos", OWNER)
    t = re.sub(r"\bmajed-(?=[a-z])", f"{OWNER}-", t)
    t = t.replace("Majed Alzaabi", OWNER).replace("ماجد الزعابي", AR_NAME)
    t = t.replace("الزعابي", "").replace("ماجد", AR_NAME)
    t = re.sub(r"\bMajed\b", OWNER, t)
    for i, u in enumerate(keep):
        t = t.replace(f"@@URL{i}@@", u)
    return t


def fetch():
    tmp = pathlib.Path(tempfile.mkdtemp())
    subprocess.run(["git", "clone", "-q", "--depth", "1",
                    f"https://github.com/{CFG['upstream']}.git", str(tmp / "up")], check=True)
    src = tmp / "up" / CFG.get("subdir", "")
    for p in ROOT.iterdir():
        if p.name not in KEEP:
            shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
    for p in src.iterdir():
        if p.name in KEEP:
            continue
        dst = ROOT / p.name
        shutil.copytree(p, dst, symlinks=True) if p.is_dir() else shutil.copy2(p, dst)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rebrand():
    for f in ROOT.rglob("*"):
        rel = f.relative_to(ROOT)
        if not f.is_file() or rel.parts[0] in KEEP or f.name == "LICENSE":
            continue
        if f.suffix.lower() not in TEXT_EXT:
            continue
        try:
            t = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        t2 = rebrand_text(t)
        if t2 != t:
            f.write_text(t2, encoding="utf-8")
    pj = ROOT / ".claude-plugin" / "plugin.json"
    d = json.loads(pj.read_text(encoding="utf-8"))
    d["name"] = NAME
    d["author"] = AUTHOR
    d["homepage"] = d["repository"] = f"https://github.com/{REPO}"
    save(pj, d)
    save(ROOT / ".claude-plugin" / "marketplace.json", {
        "name": NAME,
        "owner": AUTHOR,
        "description": d.get("description", ""),
        "plugins": [{"name": NAME, "source": "./", "description": d.get("description", ""),
                     "version": d.get("version", "1.0.0")}],
    })


if __name__ == "__main__":
    fetch()
    rebrand()
