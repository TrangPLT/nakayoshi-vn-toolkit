"""Create a translation project for another game of the series from the toolkit bundled with the skill.

    python new_game.py DEST --rom NEW.gbc [--reference GAME1.gbc] [--emulator-from PROJECT]

DEST           new or empty folder
--rom          the new game's unmodified Japanese ROM (copied to DEST/rom/cakeya.gbc, the name the tools expect)
--reference    unmodified game 1 ROM: runs tools/re/probe.py and saves the result to DEST/docs/probe.txt
--emulator-from  a project that has tools/mesen/ and tools/skill/ (neither is bundled); they are copied
"""
import argparse
import os
import shutil
import subprocess
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = os.path.join(SKILL, "assets", "toolkit")
REFERENCES = os.path.join(SKILL, "references")
ART = ("menuart.py", "logoart.py", "labelart.py", "labelart2.py")     # game 1 lettering: kept as examples, must not be applied to another game


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest")
    ap.add_argument("--rom", required=True)
    ap.add_argument("--reference")
    ap.add_argument("--emulator-from")
    a = ap.parse_args()
    if not os.path.isdir(TOOLKIT):
        sys.exit("no bundled toolkit at %s: run the installed copy of this script (see install.py)" % TOOLKIT)
    for path in (a.rom, a.reference):
        if path and not os.path.isfile(path):
            sys.exit("file not found: " + path)
    dest = os.path.abspath(a.dest)
    if os.path.exists(dest) and os.listdir(dest):
        sys.exit("destination is not empty: " + dest)

    shutil.copytree(TOOLKIT, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    for sub in ("rom", "translation", "build", "work", os.path.join("docs", "examples")):
        os.makedirs(os.path.join(dest, sub), exist_ok=True)
    for name in ART:
        src = os.path.join(dest, "cakeya", name)
        if os.path.exists(src):
            os.replace(src, os.path.join(dest, "docs", "examples", name))
    for name in os.listdir(REFERENCES):
        target = "translation" if name == "GLOSSARY.md" else "docs"
        shutil.copy2(os.path.join(REFERENCES, name), os.path.join(dest, target, name))
    shutil.copy2(a.rom, os.path.join(dest, "rom", "cakeya.gbc"))
    with open(os.path.join(dest, "README.md"), "w", encoding="utf-8") as f:
        f.write("# New Nakayoshi Cooking Series translation\n\nMade from the game 1 toolkit.  Start with "
                "`docs/SERIES_PLAYBOOK.md`.  **The constants in `cakeya/` still describe game 1.**\n")

    if a.emulator_from:
        for sub in (os.path.join("tools", "mesen"), os.path.join("tools", "skill")):
            src = os.path.join(a.emulator_from, sub)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(dest, sub), dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns("__pycache__"))
            else:
                print("not copied (missing): " + src)

    print("project created in", dest)
    if a.reference:
        r = subprocess.run([sys.executable, os.path.join("tools", "re", "probe.py"), os.path.join("rom", "cakeya.gbc"),
                            os.path.abspath(a.reference)], cwd=dest, capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        with open(os.path.join(dest, "docs", "probe.txt"), "w", encoding="utf-8") as f:
            f.write(r.stdout + r.stderr)
        print(r.stdout + r.stderr)
    print("next: docs/SERIES_PLAYBOOK.md, step 1 (probe) and step 2 (constants).  Nothing is committed to git.")


if __name__ == "__main__":
    main()
