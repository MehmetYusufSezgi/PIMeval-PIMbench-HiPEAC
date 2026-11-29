// Exercise stock in-place vector addition on each chunk of the published length.
#include "libpimeval.h"
#include "util.h"

#include <cstdint>
#include <iostream>
#include <vector>

int main(int argc, char** argv)
{
    if (argc != 3 || !createDevice(nullptr) || pimIsAnalysisMode()) return 2;
    const uint64_t length = std::stoull(argv[1]);
    const uint64_t chunkSize = std::stoull(argv[2]);
    if (!length || !chunkSize || length % chunkSize) return 2;
    std::vector<int32_t> left(chunkSize), right(chunkSize);
    for (uint64_t start = 0; start < length; start += chunkSize) {
        for (uint64_t i = 0; i < chunkSize; ++i) {
            left[i] = static_cast<int32_t>((start + i) % 255) - 127;
            right[i] = static_cast<int32_t>((start + i) % 257) - 128;
        }
        const PimObjId input = pimAlloc(PIM_ALLOC_AUTO, chunkSize, PIM_INT32);
        if (input == -1) return 1;
        const PimObjId other = pimAllocAssociated(input, PIM_INT32);
        if (other == -1 || pimCopyHostToDevice(left.data(), input) != PIM_OK ||
            pimCopyHostToDevice(right.data(), other) != PIM_OK ||
            pimAdd(input, other, input) != PIM_OK ||
            pimCopyDeviceToHost(input, left.data()) != PIM_OK) return 1;
        for (uint64_t i = 0; i < chunkSize; ++i) {
            const int32_t expected = static_cast<int32_t>((start + i) % 255 + (start + i) % 257) - 255;
            if (left[i] != expected) {
                std::cerr << "Mismatch at index " << start + i << '\n';
                return 1;
            }
        }
        if (pimFree(other) != PIM_OK || pimFree(input) != PIM_OK) return 1;
        std::cout << "Verified through element count: " << start + chunkSize << std::endl;
    }
    std::cout << "Verified every sum: " << length << '\n';
    pimShowStats();
}
