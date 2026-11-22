// Functional check of the stock horizontal prefix-sum PIM command sequence.
#include "libpimeval.h"
#include "util.h"

#include <cstdint>
#include <iostream>
#include <vector>

int main(int argc, char** argv)
{
    if (argc != 2 || !createDevice(nullptr) || pimIsAnalysisMode()) return 2;
    const uint64_t length = std::stoull(argv[1]);
    if (length == 0 || length > (1ULL << 30)) return 2;
    PimDeviceProperties props;
    if (pimGetDeviceProperties(&props) != PIM_OK || !props.isHLayoutDevice) return 2;

    const PimObjId input = pimAlloc(PIM_ALLOC_AUTO, length, PIM_INT32);
    if (input == -1) return 1;
    std::vector<int32_t> values(length);
    for (uint64_t i = 0; i < length; ++i) values[i] = i & 1;
    if (pimCopyHostToDevice(values.data(), input) != PIM_OK) return 1;

    const PimObjId output = pimAllocAssociated(input, PIM_INT32);
    if (output == -1 || pimPrefixSum(input, output) != PIM_OK ||
        pimCopyDeviceToHost(output, values.data()) != PIM_OK) return 1;
    for (uint64_t i = 0; i < length; ++i) {
        if (values[i] != static_cast<int32_t>((i + 1) / 2)) {
            std::cerr << "Mismatch at index " << i << " actual=" << values[i] << '\n';
            return 1;
        }
    }
    if (pimFree(output) != PIM_OK || pimFree(input) != PIM_OK) return 1;
    std::cout << "Verified every prefix: " << length << '\n';
    pimShowStats();
}
