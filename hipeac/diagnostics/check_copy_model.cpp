#include "pimPerfEnergyBase.h"

#include <iomanip>
#include <iostream>

int main(int argc, char** argv)
{
  if (argc < 2) {
    std::cerr << "Usage: check_copy_model profile.ini [profile.ini ...]\n";
    return 2;
  }

  std::cout << "profile,ranks,chips_per_rank,direction,modeled_copy_ms,"
               "reported_copy_energy_mj,background_energy_mj,read_or_write_event_pj\n";
  std::cout << std::setprecision(17);
  for (int index = 1; index < argc; ++index) {
    const auto profile = pimParamsDram::createFromConfig(argv[index]);
    const auto chips = profile->getNumChipsPerRank();
    for (unsigned ranks : {1U, 2U}) {
      const pimPerfEnergyModelParams parameters(PIM_DEVICE_BANK_LEVEL, ranks, *profile);
      const pimPerfEnergyBase model(parameters);
      for (PimCmdEnum command : {PimCmdEnum::COPY_H2D, PimCmdEnum::COPY_D2H}) {
        const auto copy = model.getPerfEnergyForBytesTransfer(command, 1U << 20);
        const auto background = profile->getMwIDD3N() * 0.001 * chips * ranks * copy.m_msRuntime;
        const auto eventPj = command == PimCmdEnum::COPY_H2D ? profile->getPjWrite() : profile->getPjRead();
        std::cout << argv[index] << ',' << ranks << ',' << chips << ','
                  << (command == PimCmdEnum::COPY_H2D ? "H2D" : "D2H") << ','
                  << copy.m_msRuntime << ',' << copy.m_mjEnergy << ',' << background << ','
                  << eventPj << '\n';
      }
    }
  }
}
