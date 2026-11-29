// Exercises the corrected AES-256-ECB PIM trace and checks a known-answer block.
#define main stock_aes_main
#include "aes_model_core.cpp"
#undef main

#include <array>

int main(int argc, char** argv)
{
    if (argc != 3 || !createDevice(nullptr)) return 2;
    const std::string phase = argv[1];
    if (phase != "encrypt" && phase != "decrypt") return 2;
    const bool encrypt = phase == "encrypt";
    const unsigned blocks = std::stoul(argv[2]);
    const bool analyze = pimIsAnalysisMode();
    if (blocks == 0 || (!analyze && blocks != 1)) return 2;
    std::cout << "AES-256-ECB " << phase << " blocks=" << blocks << '\n';

    const std::array<uint8_t, 16> ciphertext = {
        0x8e, 0xa2, 0xb7, 0xca, 0x51, 0x67, 0x45, 0xbf,
        0xea, 0xfc, 0x49, 0x90, 0x4b, 0x49, 0x60, 0x89,
    };
    uint8_t key[32];
    for (unsigned i = 0; i < sizeof key; ++i) key[i] = i;

    std::vector<PIMAuxilary*> objects(16);
    objects[0] = new PIMAuxilary(PIM_ALLOC_AUTO, blocks, PIM_UINT8);
    for (unsigned i = 1; i < 16; ++i) objects[i] = new PIMAuxilary(objects[0]);
    for (unsigned i = 0; i < 16; ++i) {
        objects[i]->array[0] = encrypt ? i * 0x11 : ciphertext[i];
        if (pimCopyHostToDevice(objects[i]->array.data(), objects[i]->pimObjId) != PIM_OK) return 1;
    }
    std::memcpy(ctx_key_global, key, sizeof key);
    if (encrypt) {
        encryptdemo(key, &objects);
    } else {
        // The stock decryption measurement starts with ciphertext resident.
        pimResetStats();
        decryptdemo(key, &objects);
        pimShowStats();
    }
    for (unsigned i = 0; i < 16; ++i) {
        auto* object = objects[i];
        if (pimCopyDeviceToHost(object->pimObjId, object->array.data()) != PIM_OK) return 1;
        if (!analyze && object->array[0] != (encrypt ? ciphertext[i] : i * 0x11)) return 1;
        pimFree(object->pimObjId);
        delete object;
    }
    if (encrypt) pimShowStats();
    std::cout << (analyze ? "Completed AES model\n" : "Known-answer block verified\n");
}
