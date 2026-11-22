#include "libpimeval.h"
#include <vector>
#include <iostream>
int main() {
 if(pimCreateDevice(PIM_FUNCTIONAL,1,128,32,1024,8192)!=PIM_OK)return 1;
 auto id=pimAlloc(PIM_ALLOC_AUTO,1024,PIM_INT32);
 if(id<0 || pimBroadcastInt(id,7)!=PIM_OK)return 2;
 std::vector<int> result(1024);
 if(pimCopyDeviceToHost(id,result.data())!=PIM_OK)return 3;
 for(int v:result)if(v!=7)return 4;
 std::cout<<"BROADCAST VERIFIED\n";
 pimShowStats();pimFree(id);pimDeleteDevice();return 0;
}
