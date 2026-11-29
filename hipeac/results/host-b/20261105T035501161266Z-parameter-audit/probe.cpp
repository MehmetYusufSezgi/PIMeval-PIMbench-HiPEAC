// Inspect the compiled parameter factory. Raw energy getter values retain their
// existing convention; names alone do not establish physical pJ accuracy.
#include "pimParamsDram.h"
#include <exception>
#include <iomanip>
#include <iostream>

int main(int argc, char** argv)
{
  if (argc < 2) {
    std::cerr << "Usage: inspect_memory_parameters <memory.ini> [...]\n";
    return 2;
  }
  std::cout << "profile,tck_ns,row_read_ns,row_activate_ns,row_precharge_ns,"
               "tccd_s_ns,tccd_l_ns,device_width_bits,burst_length,derived_gdl_bits,"
               "chips_per_rank,rank_bw_label_gbps,activate_raw,precharge_raw,"
               "actpre_raw,read_raw,write_raw,logic_raw,active_background_mw\n";
  std::cout << std::setprecision(12);
  try {
    for (int i = 1; i < argc; ++i) {
      auto p = pimParamsDram::createFromConfig(argv[i]);
      std::cout << argv[i] << ',' << p->gettCK() << ',' << p->getNsRowRead()
                << ',' << p->getNsRowActivate() << ',' << p->getNsRowPrecharge()
                << ',' << p->getNsTCCD_S() << ',' << p->getNsTCCD_L()
                << ',' << p->getDeviceWidth() << ',' << p->getBurstLength()
                << ',' << p->getDeviceWidth() * p->getBurstLength()
                << ',' << p->getNumChipsPerRank() << ',' << p->getTypicalRankBW()
                << ',' << p->getPjActivate() << ',' << p->getPjPrecharge()
                << ',' << p->getPjActPre() << ',' << p->getPjRead()
                << ',' << p->getPjWrite() << ',' << p->getPjLogic()
                << ',' << p->getMwIDD3N() << '\n';
    }
  } catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
  return 0;
}
