// Check internal activation/precharge energy consistency for memory profiles.
// Compile against libpimeval; this does not validate physical energy accuracy.
#include "pimParamsDram.h"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>

int main(int argc, char** argv)
{
  if (argc < 2) {
    std::cerr << "Usage: check_activation_energy <memory.ini> [...]\n";
    return 2;
  }
  bool allOk = true;
  std::cout << "profile,activate,precharge,sum,combined,nonnegative,consistent,rank_bw,row_read_ns,tccd_s_ns\n";
  for (int i = 1; i < argc; ++i) {
    try {
      auto params = pimParamsDram::createFromConfig(argv[i]);
      const double act = params->getPjActivate();
      const double pre = params->getPjPrecharge();
      const double combined = params->getPjActPre();
      const double sum = act + pre;
      const bool finite = std::isfinite(act) && std::isfinite(pre) && std::isfinite(combined);
      const bool nonnegative = finite && act >= 0 && pre >= 0 && combined >= 0;
      const bool consistent = finite && std::abs(sum - combined) <=
          1e-9 * std::max(1.0, std::abs(combined));
      allOk = allOk && nonnegative && consistent;
      std::cout << argv[i] << ',' << std::setprecision(12) << act << ',' << pre
                << ',' << sum << ',' << combined << ',' << nonnegative
                << ',' << consistent << ',' << params->getTypicalRankBW()
                << ',' << params->getNsRowRead() << ',' << params->getNsTCCD_S() << '\n';
    } catch (const std::exception& error) {
      std::cerr << argv[i] << ": " << error.what() << '\n';
      allOk = false;
    }
  }
  return allOk ? 0 : 1;
}
