#define main original_rf_main
#include "../20261121-ml-kernel-cause-audit/rf_diagnostic.cpp"
#undef main
#include <algorithm>
int main(int argc, char** argv)
{
    if (argc != 2 || !createDevice(nullptr)) return 2;
    const unsigned trees = std::stoul(argv[1]);
    constexpr unsigned dims = 10, pathsPerTree = 32;
    const unsigned paths = trees * pathsPerTree;
    vector<vector<int>> models, signs, operators;
    getModelAndInput(paths, dims, models, signs, operators);
    vector<vector<int>> thresholds(dims, vector<int>(paths));
    auto inputs = thresholds, equality = thresholds;
    vector<int> votes(pathsPerTree, 0);
    modelParameter = thresholds;
    for (unsigned tree = 0; tree < trees; ++tree) {
        int last = -1;
        for (unsigned p = 0; p < pathsPerTree; ++p) {
            unsigned row = tree * pathsPerTree + p;
            const int input = static_cast<int>(uint64_t(row) * row % 501) - 250;
            bool match = true;
            for (unsigned col = 0; col < dims; ++col) {
                const int threshold = models[row][col];
                thresholds[col][row] = threshold;
                inputs[col][row] = input * signs[row][col];
                const bool inclusive = operators[row][col] == LEQ || operators[row][col] == GEQ;
                equality[col][row] = inclusive ? inputs[col][row] : threshold + 1;
                match &= inputs[col][row] < threshold || (inclusive && inputs[col][row] == threshold);
            }
            if (match) last = p;
        }
        if (last >= 0) ++votes[last];
    }
    modelParameter = std::move(thresholds);
    const int expected = std::max_element(votes.begin(), votes.end()) - votes.begin();
    vector<int> scratch(paths);
    const int actual = runRF(paths, trees, dims, inputs, equality, scratch);
    pimShowStats();
    std::cout << "Trees: " << trees << ", label: " << actual << ", expected: " << expected << '\n';
    if (actual != expected) return 1;
    std::cout << "Reference verified\n";
}
