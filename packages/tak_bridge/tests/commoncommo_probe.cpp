#include "takmessage.h"
#include <iostream>
#include <iterator>
#include <string>

using namespace atakmap::commoncommo;
using namespace atakmap::commoncommo::impl;
struct Log : CommoLogger {
    void log(Level, Type, const char* text, void*) override { std::cerr << text << '\n'; }
};

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    Log log;
#ifdef HAS_EXTENSION_REGISTRY
    ExtensionRegistry registry;
#endif
    std::string buffer((std::istreambuf_iterator<char>(std::cin)), {});
    if (buffer.empty() || buffer.size() > 1048576) return 3;
    try {
        TakMessage message(&log, reinterpret_cast<const uint8_t*>(buffer.data()),
                           buffer.size(),
#ifdef HAS_EXTENSION_REGISTRY
                           &registry,
#endif
                           true, true);
        if (!message.getCoTMessage()) return 4;
        uint8_t *out = nullptr;
        size_t count;
        if (std::string(argv[1]) == "xml") {
            count = message.getCoTMessage()->serialize(&out);
        } else if (std::string(argv[1]) == "mesh") {
            count = message.serializeAsProtobuf(1, &out, TakMessage::HEADER_TAKPROTO,
                                                true, false
#ifdef HAS_EXTENSION_REGISTRY
                                                , &registry, false, ExtensionIdSet{}
#endif
            );
        } else return 5;
        std::cout.write(reinterpret_cast<const char*>(out), count);
        delete[] out;
        return std::cout.good() ? 0 : 6;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
