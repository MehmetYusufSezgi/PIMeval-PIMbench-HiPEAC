// Models the stock PIMbench vector add and prefix sum call sequences.
// Adapted from PIMbench (Copyright 2024 University of Virginia, MIT).
#include "libpimeval.h"
#include "util.h"

#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>

int main(int argc, char** argv)
{
    if (argc != 3) {
        std::cerr << "Usage: vector_model_driver <vec-add|prefix-sum> <length>\n";
        return 2;
    }
    const std::string workload = argv[1];
    const uint64_t length = std::stoull(argv[2]);
    if ((workload != "vec-add" && workload != "prefix-sum") || length == 0) {
        return 2;
    }
    if (!createDevice(nullptr) || !pimIsAnalysisMode()) {
        std::cerr << "This driver requires modeling-only mode.\n";
        return 1;
    }
    std::cout << "Modeling stock " << workload << " commands at length " << length << '\n';

    // Analysis mode skips host data access in PIM_FUNCTIONAL. This placeholder
    // satisfies the copy API's non-null pointer checks without host allocation.
    int32_t unusedHostBuffer = 0;
    const PimObjId source = pimAlloc(PIM_ALLOC_AUTO, length, PIM_INT32);
    assert(source != -1);
    const PimObjId associated = pimAllocAssociated(source, PIM_INT32);
    assert(associated != -1);
    assert(pimCopyHostToDevice(&unusedHostBuffer, source) == PIM_OK);

    if (workload == "vec-add") {
        assert(pimCopyHostToDevice(&unusedHostBuffer, associated) == PIM_OK);
        assert(pimAdd(source, associated, source) == PIM_OK);
        assert(pimCopyDeviceToHost(source, &unusedHostBuffer) == PIM_OK);
    } else {
        PimDeviceProperties properties;
        assert(pimGetDeviceProperties(&properties) == PIM_OK);
        if (properties.isHLayoutDevice) {
            assert(pimPrefixSum(source, associated) == PIM_OK);
            assert(pimCopyDeviceToHost(associated, &unusedHostBuffer) == PIM_OK);
        } else {
            for (uint64_t remaining = length - 1; remaining > 0; remaining >>= 1) {
                assert(pimCopyHostToDevice(&unusedHostBuffer, associated) == PIM_OK);
                assert(pimAdd(source, associated, source) == PIM_OK);
                assert(pimCopyDeviceToHost(source, &unusedHostBuffer) == PIM_OK);
            }
        }
    }

    pimFree(associated);
    pimFree(source);
    pimShowStats();
}
