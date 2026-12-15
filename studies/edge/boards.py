"""Check serial hardware reports offline. Capture explicitly on a test board."""
import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import statistics
import time

from compression import dot, model, require, LEVELS

HERE = Path(__file__).resolve().parent
DEVICES = {
    "esp32": ["esp32.c", "iram.ld", "esp32.py"],
    "nano-r4": ["board/board.ino"],
    "teensy41": ["board/board.ino"],
}


def expected():
    w, b = model()
    h, n = 2166136261, 0
    for z, t in product(LEVELS, repeat=2):
        score = dot((0, 0, z, t), w) + b
        n += score > 0
        h = ((h ^ score) * 16777619) & 0xffffffff
    return f"OML1 {h:08X} {n:08X}"


def sources(board):
    files = ["classify.c", "board.h", *DEVICES[board]]
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in files}


def validate(board, data):
    require(data["board"] == board and data["sources"] == sources(board), "source mismatch")
    require(len(data["reports"]) == 3, "expected three sweeps")
    counter = []
    prefix = expected()
    for report in data["reports"]:
        require(re.fullmatch(prefix + r"( [0-9A-F]{8}){32}", report), f"{board} serial mismatch")
        counter.extend(int(word, 16) for word in report.split()[3:])
    require(min(counter) > 0, "counter disabled")
    print(f"{board} {prefix}, cycles/256 min {min(counter)}, "
          f"median {statistics.median(counter)}, max {max(counter)}")


def capture(board, port):
    if board == "esp32":
        import subprocess
        import sys
        result = subprocess.check_output([sys.executable, "-B", str(HERE / "esp32.py"),
                                          "--port", port], timeout=45, text=True)
        return result.strip().splitlines()[-1]
    from serial import Serial
    with Serial(port, 115200, timeout=3) as device:
        time.sleep(0.4)
        device.reset_input_buffer()
        device.write(b"?")
        return device.readline(512).decode("ascii").strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", choices=list(DEVICES))
    parser.add_argument("--port")
    args = parser.parse_args()
    if bool(args.capture) != bool(args.port):
        parser.error("--capture and --port must be given together")
    for board in ([args.capture] if args.capture else DEVICES):
        path = HERE / f"{board}.json"
        if args.capture:
            data = dict(board=board, sources=sources(board),
                        reports=[capture(board, args.port) for _ in range(3)])
            validate(board, data)
            path.write_text(json.dumps(data, indent=2) + "\n")
        elif path.exists():
            validate(board, json.loads(path.read_text()))
        else:
            print(f"{board} no serial record")


if __name__ == "__main__":
    main()
