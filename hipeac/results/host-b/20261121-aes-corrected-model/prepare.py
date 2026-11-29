"""Prepare the corrected AES trace and bound its host scratch in analysis mode."""
from difflib import unified_diff
from pathlib import Path

snapshot = Path(".hipeac-paper-scale")
result = Path("hipeac/results/host-b/20261121-aes-corrected-model")
changes = {
    snapshot / "aes_pim_encrypt_decrypt_diagnostic.cpp": (
        "aes_model_core.cpp",
        {"i < (*inputObjBuf)[0]->numElements;": "i < (*inputObjBuf)[0]->array.size();"},
    ),
    snapshot / "PIMbench/aes/PIM/PIMAuxilary.cpp": (
        "aes_model_aux.cpp",
        {
            "this->array = *(new std::vector<uint8_t>(src->numElements));":
                "this->array.resize(pimIsAnalysisMode() ? 1 : src->numElements);",
            "this->array = *(new std::vector<uint8_t>(numElements));":
                "this->array.resize(pimIsAnalysisMode() ? 1 : numElements);",
            "this->array = std::vector<uint8_t>(numElements);":
                "this->array.resize(pimIsAnalysisMode() ? 1 : numElements);",
        },
    ),
}
patch = []
for original, (name, replacements) in changes.items():
    source = original.read_text()
    updated = source
    for old, new in replacements.items():
        assert old in updated
        updated = updated.replace(old, new)
    (snapshot / name).write_text(updated)
    patch.extend(unified_diff(source.splitlines(keepends=True), updated.splitlines(keepends=True),
                              fromfile=original.name, tofile=name))
(result / "analysis-scratch.patch").write_text("".join(patch))
