#define main original_aes_main
#include "aes_pim_encrypt_decrypt_diagnostic.cpp"
#undef main

#include <iterator>

std::vector<uint8_t> readBytes(const char* path)
{
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("Cannot read fixture");
    return {std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
}

int main(int argc, char** argv)
{
    if (argc != 3 || !createDevice(nullptr) || pimIsAnalysisMode()) return 2;
    auto plaintext = readBytes(argv[1]);
    auto ciphertext = readBytes(argv[2]);
    if (plaintext.empty() || plaintext.size() % 16 || plaintext.size() != ciphertext.size()) return 2;
    const unsigned blocks = plaintext.size() / 16;
    uint8_t key[32];
    for (unsigned i = 0; i < sizeof key; ++i) key[i] = i;
    std::vector<PIMAuxilary*> objects(16);
    objects[0] = new PIMAuxilary(PIM_ALLOC_AUTO, blocks, PIM_UINT8);
    for (unsigned i = 1; i < 16; ++i) objects[i] = new PIMAuxilary(objects[0]);
    for (unsigned byte = 0; byte < 16; ++byte) {
        for (unsigned block = 0; block < blocks; ++block) {
            objects[byte]->array[block] = plaintext[16 * block + byte];
        }
        if (pimCopyHostToDevice(objects[byte]->array.data(), objects[byte]->pimObjId) != PIM_OK) return 1;
    }

    std::memcpy(ctx_key_global, key, sizeof key);
    encryptdemo(key, &objects);
    for (unsigned byte = 0; byte < 16; ++byte) {
        auto* object = objects[byte];
        if (pimCopyDeviceToHost(object->pimObjId, object->array.data()) != PIM_OK) return 1;
        for (unsigned block = 0; block < blocks; ++block) {
            if (object->array[block] != ciphertext[16 * block + byte]) return 1;
        }
    }
    std::memcpy(ctx_key_global, key, sizeof key);
    decryptdemo(key, &objects);
    for (unsigned byte = 0; byte < 16; ++byte) {
        auto* object = objects[byte];
        if (pimCopyDeviceToHost(object->pimObjId, object->array.data()) != PIM_OK) return 1;
        for (unsigned block = 0; block < blocks; ++block) {
            if (object->array[block] != plaintext[16 * block + byte]) return 1;
        }
        pimFree(object->pimObjId);
        delete object;
    }
    std::cout << "OpenSSL ciphertext and recovered plaintext verified for " << blocks << " blocks\n";
}
