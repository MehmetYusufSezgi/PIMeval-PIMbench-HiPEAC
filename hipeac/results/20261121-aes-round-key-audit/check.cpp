#define main benchmark_main
#include AES_SOURCE
#undef main

int main()
{
    uint8_t key[32];
    uint8_t plaintext[16];
    for (unsigned i = 0; i < 32; ++i) key[i] = i;
    for (unsigned i = 0; i < 16; ++i) plaintext[i] = i * 0x11;
    encryptdemo(key, plaintext, sizeof plaintext);
    for (uint8_t value : plaintext) std::printf("%02x", value);
    std::puts("");
}
