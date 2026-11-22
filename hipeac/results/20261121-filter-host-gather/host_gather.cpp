#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <vector>

int main(int argc, char** argv)
{
    if (argc != 3) return 2;
    const uint64_t size = std::stoull(argv[1]);
    const uint64_t scratchSize = std::stoull(argv[2]);
    if (size == 0 || size % 8 != 0) return 2;

    constexpr unsigned key = 10;
    std::srand(1);
    std::vector<uint64_t> keys(size);
    std::vector<uint8_t> bitmap(size), flags(size);
    uint64_t expectedCount = 0;
    uint64_t expectedSum = 0;
    for (uint64_t i = 0; i < size; ++i) {
        keys[i] = std::rand() % 1000;
        bitmap[i] = keys[i] < key;
        expectedCount += bitmap[i];
        expectedSum += bitmap[i] ? keys[i] : 0;
    }

    auto start = std::chrono::steady_clock::now();
    std::vector<int> scratch(scratchSize);
    volatile int* scratchWrites = scratch.data();
    for (uint64_t i = 0; i < scratchSize; ++i) scratchWrites[i] = std::rand() % 1000;
    const auto cachePrepared = std::chrono::steady_clock::now();
    for (uint64_t i = 0; i < size; ++i) flags[i] = bitmap[i] == 1;
    const auto bitmapPrepared = std::chrono::steady_clock::now();

    std::array<uint64_t, 8> counts{}, sums{};
    for (uint64_t i = 0; i < size; i += 8) {
        for (uint64_t lane = 0; lane < 8; ++lane) {
            if (flags[i + lane]) {
                sums[lane] += keys[i + lane];
                ++counts[lane];
            }
        }
    }
    const auto gathered = std::chrono::steady_clock::now();
    uint64_t count = 0;
    uint64_t sum = 0;
    for (unsigned lane = 0; lane < 8; ++lane) {
        count += counts[lane];
        sum += sums[lane];
    }

    using Milliseconds = std::chrono::duration<double, std::milli>;
    std::cout << std::fixed << std::setprecision(3)
              << "Pairs: " << size << '\n'
              << "Selected: " << count << " (expected " << expectedCount << ")\n"
              << "Gather checksum: " << sum << " (expected " << expectedSum << ")\n"
              << "Cache preparation ms: " << Milliseconds(cachePrepared - start).count() << '\n'
              << "Bitmap preparation ms: " << Milliseconds(bitmapPrepared - cachePrepared).count() << '\n'
              << "Host gather ms: " << Milliseconds(gathered - bitmapPrepared).count() << '\n';
    return count == expectedCount && sum == expectedSum ? 0 : 1;
}
