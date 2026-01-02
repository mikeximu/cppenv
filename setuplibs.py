#!/usr/bin/env python3
import os
import shutil
import subprocess
import tarfile
import urllib.request
from pathlib import Path

# ============================================================
# 安装目录 (容器专业开发环境)
# ============================================================
INSTALL_DIR = Path("/opt/devlibs")
SRC_DIR = Path("/tmp/libs_src")

# ============================================================
# 第三方库列表
# ============================================================
LIBS = [
    {"name": "zlib", "url": "https://github.com/madler/zlib/archive/refs/tags/v1.3.1.tar.gz", "cmake": False},
    {"name": "openssl", "url": "https://www.openssl.org/source/openssl-3.6.0.tar.gz", "cmake": False},
    {"name": "abseil-cpp", "url": "https://github.com/abseil/abseil-cpp/releases/download/20250814.1/abseil-cpp-20250814.1.tar.gz", "cmake": True},
    {"name": "fmt", "url": "https://github.com/fmtlib/fmt/archive/refs/tags/12.1.0.tar.gz", "cmake": True},
    {"name": "boost", "url": "https://boostorg.jfrog.io/artifactory/main/release/1.90.0/source/boost_1_90_0.tar.gz", "cmake": False},
    {"name": "nlohmann_json", "url": "https://github.com/nlohmann/json/archive/refs/tags/v3.12.0.tar.gz", "cmake": True},
    {"name": "spdlog", "url": "https://codeload.github.com/gabime/spdlog/tar.gz/refs/tags/v1.16.0", "cmake": True},
    {"name": "catch2", "url": "https://codeload.github.com/catchorg/Catch2/tar.gz/refs/tags/v3.12.0", "cmake": True},
]

# ============================================================
# 执行命令辅助函数
# ============================================================
def run(cmd, cwd=None):
    print(f"[RUN] {cmd}")
    subprocess.check_call(cmd, shell=True, cwd=cwd)

# ============================================================
# 清理安装目录
# ============================================================
def clean_install_dir():
    if INSTALL_DIR.exists():
        print(f"[CLEAN] Removing old install directory: {INSTALL_DIR}")
        shutil.rmtree(INSTALL_DIR)
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    for sub in ["include", "lib", "cmake"]:
        (INSTALL_DIR / sub).mkdir(parents=True, exist_ok=True)

# ============================================================
# 下载并解压库
# ============================================================
def download_and_extract(lib):
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    tar_name = lib["url"].split("/")[-1]
    tar_path = SRC_DIR / tar_name

    # 下载源包
    if not tar_path.exists():
        print(f"[DOWNLOAD] {lib['name']} from {lib['url']}")
        urllib.request.urlretrieve(lib["url"], tar_path)
    else:
        print(f"[SKIP] {lib['name']} already downloaded")

    # 解压
    print(f"[EXTRACT] {tar_name}")
    try:
        with tarfile.open(tar_path, "r:gz") as tar:
            extracted_dir_name = tar.getnames()[0].split("/")[0]
            extracted_path = SRC_DIR / extracted_dir_name
            # 删除旧解压目录
            if extracted_path.exists():
                shutil.rmtree(extracted_path)
            tar.extractall(path=SRC_DIR)
    except Exception as e:
        print(f"[ERROR] Failed to extract {tar_name}: {e}")
        if tar_path.exists():
            print(f"[CLEAN] Removing corrupted source file: {tar_path}")
            tar_path.unlink()
        raise RuntimeError(f"Extraction failed for {lib['name']}, source deleted. Please retry.") from e

    return extracted_path

# ============================================================
# 构建 CMake 库
# ============================================================
def build_cmake_lib(lib, src_path):
    build_dir = src_path / "build"
    build_dir.mkdir(exist_ok=True)
    run(f"cmake -S {src_path} -B {build_dir} -DCMAKE_BUILD_TYPE=Release "
        f"-DCMAKE_INSTALL_PREFIX={INSTALL_DIR} -DBUILD_SHARED_LIBS=OFF")
    run(f"cmake --build {build_dir} -j$(nproc) --target install")

# ============================================================
# 构建 Autotools 库
# ============================================================
def build_autotools_lib(lib, src_path):
    run(f"./configure --prefix={INSTALL_DIR}", cwd=src_path)
    run(f"make -j$(nproc)", cwd=src_path)
    run(f"make install", cwd=src_path)

# ============================================================
# 构建 Boost
# ============================================================
def build_boost(lib, src_path):
    run(f"./bootstrap.sh --prefix={INSTALL_DIR}", cwd=src_path)
    run(f"./b2 install -j$(nproc)", cwd=src_path)

# ============================================================
# 主流程
# ============================================================
def main():
    print("[INFO] Cleaning install directory...")
    clean_install_dir()

    for lib in LIBS:
        print(f"\n[INFO] Processing {lib['name']}...")
        src_path = download_and_extract(lib)
        print(f"[BUILD] {lib['name']} at {src_path}")

        # 构建逻辑
        if lib["name"] == "boost":
            build_boost(lib, src_path)
        elif lib["cmake"]:
            build_cmake_lib(lib, src_path)
        else:
            build_autotools_lib(lib, src_path)

        print(f"[DONE] {lib['name']} installed to {INSTALL_DIR}")

    print("\n[ALL DONE] All libraries installed to /opt/devlibs")

if __name__ == "__main__":
    main()
