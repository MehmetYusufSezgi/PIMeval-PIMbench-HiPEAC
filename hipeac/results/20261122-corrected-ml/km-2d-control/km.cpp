#define main original_km_main
#include "../../20261121-ml-kernel-cause-audit/km_mask_and_sum_diagnostic.cpp"
#undef main
int main(int argc, char** argv)
{
    if (argc != 2 || !createDevice(nullptr)) return 2;
    const unsigned points = std::stoul(argv[1]);
    constexpr int clusters = 20, dimensions = 2, iterations = 2;
    std::vector<std::vector<int>> data(dimensions, std::vector<int>(points));
    for (unsigned i = 0; i < points; ++i) {
        data[0][i] = static_cast<int>(i % 131) - 65;
        data[1][i] = static_cast<int>(i % 97) - 48;
    }
    std::vector<std::vector<int64_t>> centers;
    std::srand(1);
    initCentroids(clusters, dimensions, points, centers, data);
    auto expected = centers;
    for (int iter = 0; iter < iterations; ++iter) {
        std::vector<int64_t> counts(clusters), sumX(clusters), sumY(clusters), distances(clusters);
        for (unsigned i = 0; i < points; ++i) {
            for (int k = 0; k < clusters; ++k)
                distances[k] = std::abs(data[0][i] - expected[k][0]) +
                               std::abs(data[1][i] - expected[k][1]);
            const auto minimum = *std::min_element(distances.begin(), distances.end());
            for (int k = 0; k < clusters; ++k) {
                if (distances[k] != minimum) continue;
                ++counts[k];
                sumX[k] += data[0][i];
                sumY[k] += data[1][i];
            }
        }
        for (int k = 0; k < clusters; ++k) {
            if (counts[k]) expected[k] = {sumX[k] / counts[k], sumY[k] / counts[k]};
        }
    }
    runKmeans(points, dimensions, clusters, iterations, data, centers);
    pimShowStats();
    std::cout << "Points: " << points << ", clusters: " << clusters << '\n';
    if (centers != expected) return 1;
    std::cout << "Reference verified\n";
}
