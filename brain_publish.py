"""Publish the Night Camp assistant brain: encrypt manual.md -> manual.enc, copy data, bump index.json, commit, push.
usage: python brain_publish.py [--no-push]"""
import os, sys, json, glob, shutil, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
# app folder: read from app_path.txt next to this script (local only, git-ignored)
try:
    with open(os.path.join(HERE, "app_path.txt"), encoding="utf-8") as _f:
        APP = _f.read().strip()
except OSError:
    print("ไม่พบ app_path.txt — ใส่ path โฟลเดอร์แอปไว้ในไฟล์นี้ก่อน")
    sys.exit(1)
DATA_FILES = ["boss_loot", "item_names", "maps_names", "monsters_en", "monsters_names", "random_boss_areas",
              "wiki_boss_maps", "wiki_items", "wiki_maps", "wiki_monsters", "market_catalog", "wiki_runes"]
sys.path.insert(0, APP)
from nc_assist_brain import encrypt_manual, load_key, decrypt_manual


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True, encoding="utf-8")


def die(msg):
    print(msg)
    sys.exit(1)


def main():
    push = "--no-push" not in sys.argv
    if not os.path.isdir(os.path.join(HERE, ".git")):
        die("❌ ยังไม่ได้ git init")
    if "manual.md" in git("ls-files", "manual.md").stdout.split() or \
            "manual.md" in git("diff", "--cached", "--name-only").stdout.split():
        die("❌ manual.md ติด git อยู่ — ห้าม push (ต้องส่งแค่ manual.enc)")
    key = load_key(os.path.join(APP, "assist_brain_key.txt"))
    if not key:
        die("❌ หา assist_brain_key.txt ไม่เจอหรือผิดรูปแบบ")
    with open(os.path.join(HERE, "manual.md"), "r", encoding="utf-8") as f:
        plain = f.read()
    blob = encrypt_manual(plain, key)
    assert decrypt_manual(blob, key) == plain
    with open(os.path.join(HERE, "manual.enc"), "wb") as f:
        f.write(blob)
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for n in DATA_FILES:
        shutil.copyfile(os.path.join(APP, "nc_data", n + ".json"), os.path.join(HERE, "data", n + ".json"))
    md = sorted(os.path.basename(p) for p in glob.glob(os.path.join(HERE, "*.md")))
    md = [n for n in md if n not in ("manual.md", "README.md")]
    files = md + ["manual.enc"] + ["data/" + n + ".json" for n in DATA_FILES]
    ip = os.path.join(HERE, "index.json")
    ver = 0
    if os.path.isfile(ip):
        try:
            ver = int(json.load(open(ip, encoding="utf-8")).get("version", 0))
        except Exception:
            ver = 0
    ver += 1
    idx = {"version": ver, "updated": datetime.date.today().isoformat(), "files": files}
    with open(ip, "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
    bd = os.path.join(APP, "brain_bundled")
    if os.path.isdir(bd):
        shutil.rmtree(bd)
    for n in files + ["index.json"]:
        dst = os.path.join(bd, *n.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, n), dst)
    add = files + ["index.json", "README.md", ".gitignore", "brain_publish.py", "อัปเดตสมอง.bat"]
    r = git("add", "--", *[a for a in add if os.path.isfile(os.path.join(HERE, a))])
    if r.returncode:
        die("❌ git add: " + r.stderr)
    if "manual.md" in git("diff", "--cached", "--name-only").stdout.split():
        die("❌ manual.md ติด staged — หยุด")
    r = git("commit", "-m", "brain v%d" % ver)
    print(r.stdout.strip()[:200])
    if r.returncode and "nothing to commit" not in r.stdout:
        die("❌ git commit: " + r.stderr)
    if push:
        r = git("push", "-u", "origin", "HEAD:main")
        if r.returncode:
            die("❌ git push: " + r.stderr)
    print("✅ สมอง v%d ขึ้นแล้ว%s" % (ver, "" if push else " (--no-push)"))


if __name__ == "__main__":
    main()
