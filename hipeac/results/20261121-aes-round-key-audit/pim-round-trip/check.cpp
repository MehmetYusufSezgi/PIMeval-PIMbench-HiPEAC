#define main benchmark_main
#include AES_SOURCE
#undef main

int main()
{
    uint8_t key[32];
    for (unsigned i = 0; i < 32; ++i) key[i] = i;
    if (!createDevice(nullptr)) return 1;
    std::vector<PIMAuxilary*> objects(16);
    objects[0] = new PIMAuxilary(PIM_ALLOC_AUTO, 1, PIM_UINT8);
    for (unsigned i = 1; i < 16; ++i) objects[i] = new PIMAuxilary(objects[0]);
    for (unsigned i = 0; i < 16; ++i) {
        objects[i]->array[0] = i * 0x11;
        if (pimCopyHostToDevice(objects[i]->array.data(), objects[i]->pimObjId) != PIM_OK) return 1;
    }
    std::memcpy(ctx_key_global, key, sizeof key);
    encryptdemo(key, &objects);
    std::string ciphertext;
    for (auto* object : objects) {
        if (pimCopyDeviceToHost(object->pimObjId, object->array.data()) != PIM_OK) return 1;
        char hex[3];
        std::snprintf(hex, sizeof hex, "%02x", object->array[0]);
        ciphertext += hex;
    }
    std::cout << "Ciphertext: " << ciphertext << '\n';
    std::memcpy(ctx_key_global, key, sizeof key);
    decryptdemo(key, &objects);
    for (unsigned i = 0; i < 16; ++i) {
        auto* object = objects[i];
        if (pimCopyDeviceToHost(object->pimObjId, object->array.data()) != PIM_OK ||
            object->array[0] != i * 0x11) return 1;
        pimFree(object->pimObjId);
        delete object;
    }
    std::cout << "Decryption verified\n";
}
