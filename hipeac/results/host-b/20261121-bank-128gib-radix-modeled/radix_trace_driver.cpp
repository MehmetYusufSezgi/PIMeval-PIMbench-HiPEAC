// Models the stock PIMbench radix-sort PIM trace without host reshuffle.
// Adapted from PIMbench (Copyright 2024 University of Virginia, MIT).
#define main stock_radix_main
#include "../../../.hipeac-paper-scale/PIMbench/radix-sort/PIM/radix-sort.cpp"
#undef main

#include <array>

int main(int argc, char** argv)
{
    if (argc != 2 || !createDevice(nullptr) || !pimIsAnalysisMode()) return 2;
    const uint64_t elements = std::stoull(argv[1]);
    constexpr unsigned passes = 4;
    constexpr unsigned radix = 256;
    std::array<PimObjId, passes> input, compare, flags;
    for (auto& obj : input) {
        obj = pimAlloc(PIM_ALLOC_AUTO, elements, PIM_INT32);
        if (obj == -1) return 1;
    }
    for (unsigned pass = 0; pass < passes; ++pass) {
        compare[pass] = pimAllocAssociated(input[pass], PIM_INT32);
        if (compare[pass] == -1) return 1;
    }
    for (unsigned pass = 0; pass < passes; ++pass) {
        flags[pass] = pimAllocAssociated(input[pass], PIM_BOOL);
        if (flags[pass] == -1) return 1;
    }

    int32_t unusedHostBuffer = 0;
    std::vector<int64_t> counts(radix);
    for (unsigned pass = 0; pass < passes; ++pass) {
        if (pimCopyHostToDevice(&unusedHostBuffer, input[pass]) != PIM_OK) return 1;
        for (unsigned bucket = 0; bucket < radix; ++bucket) {
            if (pimEQScalar(input[pass], flags[pass], bucket << (8 * pass)) != PIM_OK ||
                pimRedSum(flags[pass], &counts[bucket], 0, elements) != PIM_OK) return 1;
        }
        runPrefixSum(radix, counts, counts);
    }
    pimShowStats();
}
