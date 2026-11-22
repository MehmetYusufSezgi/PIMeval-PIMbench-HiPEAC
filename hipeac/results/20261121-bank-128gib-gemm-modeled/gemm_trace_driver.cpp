// Models the stock PIMbench GEMM command trace with invariant host storage.
// Adapted from PIMbench (Copyright 2024 University of Virginia, MIT).
#include "libpimeval.h"
#include "util.h"

#include <cstdint>
#include <cstdlib>
#include <iostream>

void require(PimStatus status)
{
    if (status != PIM_OK) {
        std::exit(1);
    }
}

int main(int argc, char** argv)
{
    if (argc != 2 || !createDevice(nullptr) || !pimIsAnalysisMode()) {
        std::cerr << "Usage in analysis mode: gemm_trace_driver <output-columns>\n";
        return 2;
    }
    constexpr uint64_t rows = 16384;
    constexpr uint64_t inner = 4096;
    const uint64_t columns = std::stoull(argv[1]);
    std::cout << "Modeling stock GEMM trace for " << rows << 'x' << inner
              << " by " << inner << 'x' << columns << '\n';
    int32_t unusedHostBuffer = 0;
    for (uint64_t column = 0; column < columns; ++column) {
        const PimObjId source = pimAlloc(PIM_ALLOC_AUTO, rows, PIM_INT32);
        if (source == -1) return 1;
        const PimObjId product = pimAllocAssociated(source, PIM_INT32);
        const PimObjId output = pimAllocAssociated(source, PIM_INT32);
        if (product == -1 || output == -1) return 1;
        require(pimBroadcastInt(output, 0));
        for (uint64_t k = 0; k < inner; ++k) {
            require(pimCopyHostToDevice(&unusedHostBuffer, source));
            require(pimMulScalar(source, product, (k * column) % MAX_NUMBER));
            require(pimAdd(product, output, output));
        }
        require(pimCopyDeviceToHost(output, &unusedHostBuffer));
        require(pimFree(source));
        require(pimFree(product));
        require(pimFree(output));
    }
    pimShowStats();
}
