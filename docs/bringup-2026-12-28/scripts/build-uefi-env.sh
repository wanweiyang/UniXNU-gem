#!/bin/bash
set -e
W=/tmp/padmacos-research/uefi-liuqin
T=/tmp/padmacos-research/UniXNU
NDK=/Users/wwy/Library/Android/sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/darwin-x86_64/bin
export WORKSPACE=$W
export EDK_TOOLS_PATH=$W/Mu_Basecore/BaseTools
export CONF_PATH=/tmp/edk2-conf
export PACKAGES_PATH="$T/drivers/DarwinBoot:$W:$W/Platforms/Lenovo:$W/Platforms/Nothing:$T/package:$W/Mu_Basecore:$W/Common/Mu:$W/Common/Mu_OEM_Sample:$W/Silicon/Qualcomm:$W/Silicon/Silicium:$W/Silicium-ACPI:$W/Silicium-ACPI/Platforms/Nothing:$W/Silicium-ACPI/Silicon/Qualcomm"
export PYTHON_COMMAND=/Users/wwy/.local/bin/python3.11
export CLANG_BIN=$NDK/
export PATH="/tmp/edk2-conf/bin:$W/Mu_Basecore/BaseTools/BinWrappers/PosixLike:$W/Mu_Basecore/BaseTools/Source/C/bin:$NDK:/usr/bin:/bin:/usr/sbin:/sbin"
export SOURCE_DATE_EPOCH=1735310000
cd "$W"
build -p Platforms/Lenovo/gemPkg/gem.dsc -a AARCH64 -b DEBUG -t CLANGPDB -n 8 \
 -D FD_BASE=0xa7100000 -D FD_SIZE=0x300000 -D FD_BLOCKS=0x300 \
 -D ENABLE_SECUREBOOT=0 -D MEMORY_PROTECTION=TRUE -D SHIP_MODE=FALSE \
 -D DEVICE_MODEL=gem -D UNIXNU=1 -D BUILDID_STRING=gem-el1-slice0
