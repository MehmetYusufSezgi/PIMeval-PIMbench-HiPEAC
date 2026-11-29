"""Prepare an analysis-only storage variant of the pinned simulator."""
from difflib import unified_diff
from pathlib import Path
import shutil

baseline = Path(".hipeac-paper-scale/libpimeval")
target = Path(".hipeac-paper-scale/model-storage-lib")
capture = Path("hipeac/results/host-b/20261121-vector-model-storage-retry")
target.mkdir(exist_ok=True)
shutil.copytree(baseline / "src", target / "src", dirs_exist_ok=True)
shutil.copy2(baseline / "Makefile", target)

replacements = {
    "pimResMgr.h": (
        "    m_data.resize(m_numElements * m_bytesPerElement);",
        "    if (allocateStorage()) {\n      m_data.resize(m_numElements * m_bytesPerElement);\n    }",
    ),
    "pimResMgr.cpp": (
        '#include "pimResMgr.h"       // for pimResMgr',
        '#include "pimResMgr.h"       // for pimResMgr\n#include "pimSim.h"\n\nbool pimDataHolder::allocateStorage()\n'
        '{\n  const pimSim* sim = pimSim::get();\n'
        '  return !sim->isAnalysisMode() || sim->getDeviceType() != PIM_FUNCTIONAL;\n}',
    ),
}
patch = []
for filename, (old, new) in replacements.items():
    path = target / "src" / filename
    source = path.read_text()
    assert source.count(old) == 1
    updated = source.replace(old, new)
    if filename.endswith(".h"):
        marker = "class pimDataHolder\n{"
        assert updated.count(marker) == 1
        updated = updated.replace(marker, marker + "\n  static bool allocateStorage();")
    path.write_text(updated)
    patch.extend(unified_diff(source.splitlines(keepends=True), updated.splitlines(keepends=True),
                              fromfile=f"stock/{filename}", tofile=f"analysis-storage/{filename}"))
(capture / "storage.patch").write_text("".join(patch))
