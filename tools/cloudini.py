#!/usr/bin/env python3
"""Install and load the pinned official Cloudini decoder; no ROS or C++ build."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import platform
import shutil
import tempfile
import urllib.request
import zipfile

VERSION = "1.5.1"
ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get("BERLIN_WATERS_CLOUDINI_DIR", ROOT / ".tools" / f"cloudini-{VERSION}")).expanduser()
RELEASE = f"https://github.com/facontidavide/cloudini/releases/download/{VERSION}"
RAW = f"https://raw.githubusercontent.com/facontidavide/cloudini/{VERSION}"
DECODER_SHA = "8c12af23933f8847b072d8175f74183fd021adaa980cdad8c7aecdca6cc35437"
WASM_SHA = "a8f5fd41a9de1ec0cd309ac4e7e384d47031611388e54ea02b56c8df93d78b22"
ZIP_SHA = "690521ee88b47e8deec332fe76e8084d31ede1e186c6fbf22912568205cb24b8"
APPIMAGE_SHA = "52781a215d11ff7b48cc700b7da096a71b7268dd4756979dfcaeffb03f63868b"
COMPRESSED_TYPE = "point_cloud_interfaces/msg/CompressedPointCloud2"
POINTCLOUD_TYPE = "sensor_msgs/msg/PointCloud2"
POINTCLOUD_TYPES = {POINTCLOUD_TYPE, COMPRESSED_TYPE}


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _valid(path: Path, expected: str) -> bool:
    return path.is_file() and _digest(path.read_bytes()) == expected


def _download(url: str, expected: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "BerlinWaters-tools"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    if _digest(data) != expected:
        raise RuntimeError(f"Cloudini download checksum mismatch: {url}")
    return data


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def install_runtime() -> Path:
    """Download verified upstream release files once; reuse the local installation."""
    python = RUNTIME / "cloudini_decoder.py"
    wasm = RUNTIME / "cloudini_wasm.wasm"
    if _valid(python, DECODER_SHA) and _valid(wasm, WASM_SHA):
        return RUNTIME
    print(f"Installing Cloudini {VERSION} decoder...", flush=True)
    if not _valid(python, DECODER_SHA):
        _write(python, _download(f"{RAW}/cloudini_py/cloudini_decoder.py", DECODER_SHA))
    if not _valid(wasm, WASM_SHA):
        archive = _download(f"{RELEASE}/cloudini-wasm-{VERSION}.zip", ZIP_SHA)
        data = zipfile.ZipFile(io.BytesIO(archive)).read("cloudini_wasm.wasm")
        if _digest(data) != WASM_SHA:
            raise RuntimeError("Cloudini WebAssembly checksum mismatch")
        _write(wasm, data)
    return RUNTIME


def converter_command(explicit: str | None = None) -> list[str]:
    """Resolve an explicit converter, or install the official Linux AppImage."""
    if explicit:
        binary = shutil.which(str(Path(explicit).expanduser()))
        if binary is None:
            raise RuntimeError(f"Cloudini converter not found: {explicit}")
        return [binary]
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        raise RuntimeError("Full-bag decoding needs --converter on this platform; direct extraction works with the Python decoder")
    path = RUNTIME / f"cloudini_rosbag_converter-{VERSION}-x86_64.AppImage"
    if not _valid(path, APPIMAGE_SHA):
        print(f"Installing Cloudini {VERSION} bag converter...", flush=True)
        _write(path, _download(f"{RELEASE}/{path.name}", APPIMAGE_SHA))
    path.chmod(0o755)
    # Run without FUSE or a system installation.
    return [str(path), "--appimage-extract-and-run"]


class MessageDecoder:
    """Decode one Cloudini point-data payload at a time."""
    def __init__(self) -> None:
        try:
            import wasmtime  # noqa: F401
        except ImportError as error:
            raise RuntimeError("Run python3 tools/setup.py to install the tools") from error
        runtime = install_runtime()
        spec = importlib.util.spec_from_file_location("_berlin_cloudini_upstream", runtime / "cloudini_decoder.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with redirect_stdout(io.StringIO()):
            self.decoder = module.CloudiniDecoder(str(runtime / "cloudini_wasm.wasm"))
        from rosbags.typesys import Stores, get_typestore
        self.typestore = get_typestore(Stores.ROS2_HUMBLE)
        self.output_ptr = 0
        self.capacity = 0

    def decode_points(self, raw: bytes) -> bytes:
        d = self.decoder
        raw = bytes(raw)
        header = d.get_header_info(raw)
        data_size = int(header["width"]) * int(header["height"]) * int(header["point_step"])
        required = data_size + len(raw) + 4096
        if required > 512 * 1024 * 1024:
            raise ValueError("Cloudini message exceeds the 512 MiB decoder buffer limit")
        if required > self.capacity:
            if self.output_ptr:
                d.deallocate(self.output_ptr)
            self.output_ptr = d.allocate(required)
            self.capacity = required
        pointer = d.allocate(len(raw))
        if not self.output_ptr or not pointer:
            raise RuntimeError("Cloudini could not allocate message buffers")
        try:
            d.write_bytes(pointer, raw)
            size = d._call(d.decode_compressed_msg, pointer, len(raw), self.output_ptr)
            if not size or size > self.capacity:
                raise ValueError("Cloudini could not decode the compressed point cloud")
            return d.read_bytes(self.output_ptr, size)
        finally:
            d.deallocate(pointer)


def deserialize_message(reader, raw: bytes, message_type: str, decoder: MessageDecoder | None = None):
    """Use the normal ROS deserializer, decoding Cloudini clouds when needed."""
    if message_type == COMPRESSED_TYPE:
        if decoder is None:
            raise RuntimeError("Cloudini decoder was not initialized")
        compressed = reader.deserialize(raw, message_type)
        if str(compressed.format).lower() != "cloudini":
            raise ValueError(f"unsupported point-cloud compression: {compressed.format}")
        import numpy as np
        data = decoder.decode_points(raw)
        if len(data) != int(compressed.height) * int(compressed.row_step):
            raise ValueError("decoded point data does not match the recorded cloud dimensions")
        return decoder.typestore.types[POINTCLOUD_TYPE](
            header=compressed.header, height=compressed.height, width=compressed.width,
            fields=compressed.fields, is_bigendian=compressed.is_bigendian,
            point_step=compressed.point_step, row_step=compressed.row_step,
            data=np.frombuffer(data, dtype=np.uint8), is_dense=compressed.is_dense,
        )
    return reader.deserialize(raw, message_type)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="install the decoder used by extraction and Rerun")
    parser.parse_args()
    print(f"Cloudini decoder ready: {install_runtime()}")
