#!/usr/bin/env bash
# Offline optional test helper. Build only the external codec in a disposable directory.
set -euo pipefail
if [[ $# -ne 2 || -e $2 ]]; then
    echo "usage: $0 PATH_TO_COMMONCOMMO_CORE NEW_OUTPUT_DIRECTORY" >&2
    exit 2
fi
core=$(cd "$1" && pwd)
probe=$(cd "$(dirname "$0")" && pwd)/commoncommo_probe.cpp
mkdir "$2"
cd "$2"
mkdir protobuf
impl=$core/impl
protoc -I "$impl/protobuf" --cpp_out=protobuf "$impl"/protobuf/*.proto
read -r -a flags <<< "$(pkg-config --cflags protobuf-lite libxml-2.0 openssl)"
read -r -a libs <<< "$(pkg-config --libs protobuf-lite libxml-2.0 openssl)"
flags+=(-std=c++20 -ffunction-sections -fdata-sections -fvisibility=hidden
        -I. -Iprotobuf -I"$core/include" -I"$impl")
if grep -q ExtensionRegistry "$impl/takmessage.h"; then
    flags+=(-DHAS_EXTENSION_REGISTRY)
fi
platform=()
case $(uname -s) in
    Darwin)
        # The unused Linux socket constructor in platform.cpp is discarded at link time.
        platform+=(-DSOCK_CLOEXEC=0)
        link=-Wl,-dead_strip ;;
    Linux) link=-Wl,--gc-sections ;;
    *) echo "Unsupported probe build platform" >&2; exit 2 ;;
esac
compiler=${CXX:-c++}
"$compiler" "${flags[@]}" ${platform[@]+"${platform[@]}"} -c "$impl/platform.cpp"
"$compiler" "${flags[@]}" -c "$probe" "$impl"/{commothread,commotime,cotmessage,internalutils,platformthread,takmessage}.cpp protobuf/*.pb.cc
"$compiler" "$link" -o probe ./*.o "${libs[@]}" -lcurl -pthread
echo "$PWD/probe"
