"""Prepare an isolated analysis build that caches the first available row."""
from difflib import unified_diff
from pathlib import Path
import shutil

snapshot = Path(".hipeac-paper-scale")
baseline = snapshot / "model-storage-lib"
target = snapshot / "aes-first-free-lib"
capture = Path("hipeac/results/host-b/20261122-corrected-aes-horizontal/allocator-check")
target.mkdir(exist_ok=True)
shutil.copytree(baseline / "src", target / "src", dirs_exist_ok=True)
shutil.copy2(baseline / "Makefile", target)

replacements = {
    "pimResMgr.h": {
        "    unsigned m_totRowsInUse = 0;":
            "    unsigned m_totRowsInUse = 0;\n    unsigned m_firstFreeRow = 0;",
    },
    "pimResMgr.cpp": {
        "findAvailRange(unsigned numRowsToAlloc)\n{\n  unsigned prevAvail = 0;":
            """findAvailRange(unsigned numRowsToAlloc)
{
  if (numRowsToAlloc == 1) {
    auto it = m_rangesInUse.lower_bound({m_firstFreeRow, 0});
    while (it != m_rangesInUse.end() && it->first.first == m_firstFreeRow) {
      m_firstFreeRow += it->first.second;
      ++it;
    }
    return m_firstFreeRow;
  }
  unsigned prevAvail = 0;""",
        "  m_totRowsInUse += range.second;":
            """  m_totRowsInUse += range.second;
  if (range.first <= m_firstFreeRow && m_firstFreeRow - range.first < range.second) {
    m_firstFreeRow = range.first + range.second;
  }""",
        "deleteObj(PimObjId objId)\n{\n  for":
            "deleteObj(PimObjId objId)\n{\n  m_firstFreeRow = 0;\n  for",
        "  if (!success) {\n    for (const auto &range : m_newAlloc)":
            "  if (!success) {\n    m_firstFreeRow = 0;\n    for (const auto &range : m_newAlloc)",
    },
}
patch = []
for name, changes in replacements.items():
    path = target / "src" / name
    base = path.read_text()
    changed = base
    for old, new in changes.items():
        assert changed.count(old) == 1, name
        changed = changed.replace(old, new)
    path.write_text(changed)
    patch.extend(unified_diff(base.splitlines(keepends=True), changed.splitlines(keepends=True),
                              fromfile=f"stock/{name}", tofile=f"first-free/{name}"))
(capture / "allocator.patch").write_text("".join(patch))
