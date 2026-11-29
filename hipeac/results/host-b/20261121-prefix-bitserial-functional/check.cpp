// Functional check of the stock bit-serial prefix-sum PIM command sequence.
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
    if (pimGetDeviceProperties(&props) != PIM_OK || props.isHLayoutDevice) return 2;

    const PimObjId input = pimAlloc(PIM_ALLOC_AUTO, length, PIM_INT32);
    if (input == -1) return 1;
    std::vector<int32_t> values(length);
    for (uint64_t i = 0; i < length; ++i) values[i] = i & 1;
    if (pimCopyHostToDevice(values.data(), input) != PIM_OK) return 1;

    const PimObjId mask = pimAllocAssociated(input, PIM_INT32);
    if (mask == -1) return 1;
    // Move the previous PIM output back-to-front to form the shifted mask.
    for (uint64_t shift = 1; shift < length; shift *= 2) {
        for (uint64_t i = length; i-- > shift;) values[i] = values[i - shift];
        for (uint64_t i = 0; i < shift; ++i) values[i] = 0;
        if (pimCopyHostToDevice(values.data(), mask) != PIM_OK ||
            pimAdd(input, mask, input) != PIM_OK ||
            pimCopyDeviceToHost(input, values.data()) != PIM_OK) return 1;
    }
    for (uint64_t i = 0; i < length; ++i) {
        if (values[i] != static_cast<int32_t>((i + 1) / 2)) {
            std::cerr << "Mismatch at index " << i << " actual=" << values[i] << '\n';
            return 1;
        }
    }
    if (pimFree(mask) != PIM_OK || pimFree(input) != PIM_OK) return 1;
    std::cout << "Verified every prefix: " << length << '\n';
    pimShowStats();
}
