// Models the stock PIMbench linear-regression command trace.
// Adapted from PIMbench (Copyright 2024 University of Virginia, MIT).
#define main stock_lr_main
#include "../../../.hipeac-paper-scale/PIMbench/linear-regression/PIM/lr.cpp"
#undef main

int main()
{
    if (!createDevice(nullptr) || !pimIsAnalysisMode()) return 2;
    constexpr uint64_t points = 1073741824;
    std::cout << "Modeling stock linear-regression commands for " << points << " points\n";
    // Analysis mode skips data copying, but the copy API requires a non-null pointer.
    const std::vector<int> unusedHostBuffer(1, 0);
    int64_t sx = 0, sy = 0, sxx = 0, sxy = 0;
    linearRegression(points, unusedHostBuffer, unusedHostBuffer, sx, sy, sxx, sxy);
    pimShowStats();
}
