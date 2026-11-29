// Compile with -DAUDIT_AES, -DAUDIT_KMEANS or -DAUDIT_RF.
// Include the upstream implementation unchanged; replace only its entry point.
#define main upstream_benchmark_main
#if defined(AUDIT_AES)
#include "../../../.hipeac-paper-scale/PIMbench/aes/PIM/aes.cpp"
#elif defined(AUDIT_KMEANS)
#include "km_mask_and_sum_diagnostic.cpp"
#elif defined(AUDIT_RF)
#include "../../../.hipeac-paper-scale/PIMbench/random-forest/PIM/rf.cpp"
#endif
#undef main

#if defined(AUDIT_AES)
static std::vector<uint8_t> readBytes(const char* path) {
  std::ifstream in(path, std::ios::binary);
  if (!in) throw std::runtime_error("Cannot read fixture");
  return std::vector<uint8_t>(std::istreambuf_iterator<char>(in), {});
}
int main(int argc, char** argv) {
  if (argc != 4) return 2;
  auto plain = readBytes(argv[1]);
  auto keyBytes = readBytes(argv[2]);
  auto expected = readBytes(argv[3]);
  if (plain.empty() || plain.size()%16 || keyBytes.size()!=32 || expected.size()!=plain.size()) return 2;
  uint8_t key[32]; std::copy(keyBytes.begin(), keyBytes.end(), key);
  auto cpu = plain;
  memcpy(ctx_key_global,key,32);
  encryptdemo(key,cpu.data(),cpu.size());
  std::cout << (cpu==expected ? "CPU_AES_MATCHES_OPENSSL\n" : "CPU_AES_DIFFERS_FROM_OPENSSL\n");
  if (!createDevice(nullptr)) return 3;
  std::vector<PIMAuxilary*> objects(16);
  objects[0] = new PIMAuxilary(PIM_ALLOC_AUTO, plain.size()/16, PIM_UINT8);
  for (int j=1;j<16;++j) objects[j]=new PIMAuxilary(objects[0]);
  for (size_t j=0;j<plain.size();++j) objects[j%16]->array[j/16]=plain[j];
  for (auto* obj:objects) if (pimCopyHostToDevice(obj->array.data(),obj->pimObjId)!=PIM_OK) return 3;
  memcpy(ctx_key_global,key,32);
  encryptdemo(key,&objects);
  for (auto* obj:objects) if(pimCopyDeviceToHost(obj->pimObjId,obj->array.data())!=PIM_OK) return 3;
  bool enc=true, matchesCpu=true;
  for(size_t j=0;j<expected.size();++j) {
    enc &= objects[j%16]->array[j/16]==expected[j];
    matchesCpu &= objects[j%16]->array[j/16]==cpu[j];
  }
  std::cout << (matchesCpu ? "PIM_AES_MATCHES_UPSTREAM_CPU\n" : "PIM_AES_DIFFERS_FROM_UPSTREAM_CPU\n");
  pimShowStats();
  if(!enc) std::cout<<"AES_ENCRYPT_MISMATCH\n";
  else std::cout<<"AES_ENCRYPT_VERIFIED_OPENSSL\n";
  pimResetStats();
  memcpy(ctx_key_global,key,32);
  decryptdemo(key,&objects);
  for(auto* obj:objects) if(pimCopyDeviceToHost(obj->pimObjId,obj->array.data())!=PIM_OK) return 3;
  bool dec=true;
  for(size_t j=0;j<plain.size();++j) dec &= objects[j%16]->array[j/16]==plain[j];
  pimShowStats();
  if(!dec) std::cout<<"AES_DECRYPT_MISMATCH\n";
  else std::cout<<"AES_DECRYPT_VERIFIED\n";
  for(auto* obj:objects){pimFree(obj->pimObjId);delete obj;}
  pimDeleteDevice();return enc && dec ? 0 : 1;
}
#elif defined(AUDIT_KMEANS)
int main() {
  if(!createDevice(nullptr)) return 3;
  // Two separated clusters, no distance ties; integer means known by inspection.
  std::vector<std::vector<int>> data={{0,1,2,3,10,11,12,13},{1,2,1,2,11,12,11,12}};
  std::vector<std::vector<int64_t>> centers={{0,1},{10,11}};
  runKmeans(8,2,2,1,data,centers);
  pimShowStats();
  const std::vector<std::vector<int64_t>> expected={{1,1},{11,11}};
  if(centers!=expected){
    std::cout<<"KMEANS_MISMATCH expected=(1,1),(11,11) actual=";
    for(const auto& c:centers) std::cout<<'('<<c[0]<<','<<c[1]<<')';
    std::cout<<'\n';return 1;
  }
  std::cout<<"KMEANS_VERIFIED\n";pimDeleteDevice();return 0;
}
#elif defined(AUDIT_RF)
int main() {
  if(!createDevice(nullptr)) return 3;
  // Two trees with two paths each. Only path 1 satisfies input < threshold.
  modelParameter={{0,0,0,0},{0,0,0,0}};
  std::vector<std::vector<int>> input={{2,-2,2,-2},{2,-2,2,-2}};
  std::vector<std::vector<int>> eq={{1,1,1,1},{1,1,1,1}};
  std::vector<int> hostResult(4);
  int actual=runRF(4,2,2,input,eq,hostResult);
  pimShowStats();
  if(actual!=1){std::cout<<"RF_MISMATCH expected=1 actual="<<actual<<'\n';return 1;}
  std::cout<<"RF_VERIFIED\n";pimDeleteDevice();return 0;
}
#endif
