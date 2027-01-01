"""仓库层面的静态检查：脚本可编译、README 引用的图表都存在。"""
from __future__ import annotations

import re

from conftest import ROOT

IMAGE_LINK = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")


def test_python_sources_compile():
    files = sorted(p for p in ROOT.rglob("*.py") if ".venv" not in p.parts)
    assert len(files) >= 4
    for path in files:
        compile(path.read_text(encoding="utf-8"), str(path), "exec")


def test_readme_images_exist():
    readmes = [ROOT / "README.md", *sorted((ROOT / "projects").glob("**/README.md"))]
    checked = 0
    for readme in readmes:
        for rel in IMAGE_LINK.findall(readme.read_text(encoding="utf-8")):
            if rel.startswith(("http://", "https://")):
                continue
            target = (readme.parent / rel).resolve()
            assert target.is_file(), f"{readme.relative_to(ROOT)} 引用了不存在的图片：{rel}"
            checked += 1
    assert checked >= 6
