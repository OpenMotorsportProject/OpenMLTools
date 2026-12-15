"""Original ESP32 only. Build from source, execute in RAM and reset via RTS."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
FLAGS = ["xtensa-esp32-elf-gcc", "-ffreestanding", "-nostdlib", "-std=c11", "-O2",
         "-mlongcalls", "-T", "iram.ld", "esp32.c", "classify.c"]


def run(port, image):
    import esptool
    # Reject any unexpected segments before opening the serial port.
    parsed = esptool.bin_image.LoadFirmwareImage("esp32", image.read_bytes())
    seg, = parsed.segments
    if not (seg.addr == 0x40090000 <= parsed.entrypoint < seg.addr + len(seg.data) <= 0x40094000):
        raise ValueError("Unexpected load range")
    esp = esptool.detect_chip(port)
    try:
        if esp.CHIP_NAME != "ESP32" or esp.IS_STUB:
            raise ValueError("Use an original ESP32 with the ROM loader")
        esptool.load_ram(esp, image.read_bytes())
        esp._port.timeout = 0.15
        data = b""
        stop = time.monotonic() + 4
        while time.monotonic() < stop:
            data += esp._port.read(384)
            if b"OML1 " in data and b"\n" in data.split(b"OML1 ")[1]:
                return "OML1 " + data.split(b"OML1 ")[1].splitlines()[0].decode("ascii").strip()
        raise ValueError(f"Missing OML1 report after receiving {len(data)} bytes")
    finally:
        try:
            esp.hard_reset()
        finally:
            esp._port.close()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", required=True, help="UART connected to a spare board")
    args = cli.parse_args()
    with TemporaryDirectory() as d:
        elf, image = Path(d) / "app.elf", Path(d) / "app.bin"
        subprocess.run([*FLAGS, "-o", elf], cwd=HERE, check=True, timeout=30)
        subprocess.run(["esptool", "--chip", "esp32", "elf2image", "--output", image, elf],
                       check=True, timeout=30)
        print(run(args.port, image))


if __name__ == "__main__":
    main()
