#define main original_km_main
#include "kernel.cpp"
#undef main

int main(int argc, char** argv)
{
    if (argc != 2 || !createDevice(nullptr) || pimIsAnalysisMode()) return 2;
    const unsigned points = std::stoul(argv[1]);
    constexpr int clusters = 20, dims = 2, iterations = 2;
    std::srand(1);
    std::vector<std::vector<int64_t>> centers(clusters, std::vector<int64_t>(dims));
    for (auto& center : centers) center[1] = (std::rand() % points) % MAX_NUMBER;
    auto expected = centers;
    std::vector<std::vector<int64_t>> referenceCounts(iterations, std::vector<int64_t>(clusters));
    auto referenceSums = referenceCounts;
    std::vector<int64_t> distances(clusters);
    for (int iter = 0; iter < iterations; ++iter) {
        for (int y = 0; y < MAX_NUMBER; ++y) {
            const uint64_t occurrences = points / MAX_NUMBER + (y < points % MAX_NUMBER);
            for (int k = 0; k < clusters; ++k) distances[k] = std::abs(y - expected[k][1]);
            const auto minimum = *std::min_element(distances.begin(), distances.end());
            for (int k = 0; k < clusters; ++k) {
                if (distances[k] != minimum) continue;
                referenceCounts[iter][k] += occurrences;
                referenceSums[iter][k] += occurrences * y;
            }
        }
        for (int k = 0; k < clusters; ++k) {
            if (referenceCounts[iter][k]) expected[k][1] = referenceSums[iter][k] / referenceCounts[iter][k];
        }
    }

    std::vector<std::vector<int>> data(dims, std::vector<int>(points));
    getMatrix(dims, points, 0, data);
    std::cout << "Running full functional k-means" << std::endl;
    runKmeans(points, dims, clusters, iterations, data, centers);
    pimShowStats();
    std::cout << "Verified points: " << points << ", clusters: " << clusters << '\n';
    if (centers != expected) return 1;
    std::cout << "Reference verified\n";
}
