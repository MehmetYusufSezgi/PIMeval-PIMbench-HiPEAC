// Models the stock PIMbench filter-by-key PIM phase.
// Adapted from PIMbench (Copyright 2024 University of Virginia, MIT).
#include "libpimeval.h"
#include "util.h"

#include <iostream>

int main(int argc, char** argv)
{
    if (argc != 2 || !createDevice(nullptr)) return 2;
    const uint64_t count = std::stoull(argv[1]);
    const bool modelOnly = pimIsAnalysisMode();
    constexpr uint64_t key = 10; // Stock default, 1% of keys in [0, 999].
    if (!modelOnly && count > 1048576) return 2;
    std::vector<uint64_t> keys(modelOnly ? 1 : count);
    std::vector<uint8_t> bitmap(modelOnly ? 1 : count);
    for (uint64_t i = 0; i < keys.size(); ++i) keys[i] = i % 1000;

    std::cout << "Filter PIM phase, keys=" << count << ", predicate: key < " << key << '\n';
    const PimObjId source = pimAlloc(PIM_ALLOC_AUTO, count, PIM_UINT64);
    if (source == -1) return 1;
    const PimObjId selected = pimAllocAssociated(source, PIM_BOOL);
    if (selected == -1 ||
        pimCopyHostToDevice(keys.data(), source) != PIM_OK ||
        pimLTScalar(source, selected, key) != PIM_OK ||
        pimCopyDeviceToHost(selected, bitmap.data()) != PIM_OK) return 1;

    if (!modelOnly) {
        for (uint64_t i = 0; i < count; ++i) {
            if (bitmap[i] != (keys[i] < key)) {
                std::cerr << "Wrong answer at bitmap index " << i << '\n';
                return 1;
            }
        }
        std::cout << "Filter bitmap verified\n";
    }
    pimShowStats();
    pimFree(source);
    pimFree(selected);
}
