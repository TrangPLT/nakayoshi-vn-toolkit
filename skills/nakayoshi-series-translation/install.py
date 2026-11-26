"""Install (or refresh) the skill for Claude Code from this repository.

    python skills/nakayoshi-series-translation/install.py [--dest FOLDER]

Default destination: ~/.claude/skills/nakayoshi-series-translation.  The bundled toolkit is a copy of the files git tracks
(plus uncommitted changes to them).  The translation sheets, ROMs, builds and the emulator are never included.  Files that
were removed from the repository stay in an older installed copy until you delete that folder.
"""
import argparse
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
NAME = os.path.basename(HERE)
TOOLKIT_PREFIXES = ("cakeya/", "tools/")
TOOLKIT_FILES = (".gitignore", "Apply_Patch.bat", "Build_Patch.bat", "Check_Sheet.bat", "Extract_Text.bat")
REFERENCES = {"docs/SERIES_PLAYBOOK.md": "SERIES_PLAYBOOK.md", "docs/ROM_NOTES.md": "ROM_NOTES.md",
              "translation/GLOSSARY.md": "GLOSSARY.md", "README.md": "GAME1_README.md"}


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=os.path.join(os.path.expanduser("~"), ".claude", "skills", NAME))
    dest = os.path.abspath(ap.parse_args().dest)
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True).stdout.decode()
    toolkit = [p for p in tracked.split("\0") if p.startswith(TOOLKIT_PREFIXES) or p in TOOLKIT_FILES]
    for p in toolkit:
        copy(os.path.join(REPO, p), os.path.join(dest, "assets", "toolkit", p))
    for src, name in REFERENCES.items():
        copy(os.path.join(REPO, src), os.path.join(dest, "references", name))
    with open(os.path.join(dest, "references", "game1.txt"), "w", encoding="utf-8") as f:
        f.write("Game 1 project (reference ROM rom/cakeya.gbc, emulator tools/):\n%s\n" % REPO)
    copy(os.path.join(HERE, "SKILL.md"), os.path.join(dest, "SKILL.md"))
    copy(os.path.join(HERE, "new_game.py"), os.path.join(dest, "scripts", "new_game.py"))
    shutil.copytree(os.path.join(HERE, "agents"), os.path.join(dest, "agents"), dirs_exist_ok=True)
    print("installed %d toolkit files and %d references to %s" % (len(toolkit), len(REFERENCES) + 1, dest))


if __name__ == "__main__":
    main()
