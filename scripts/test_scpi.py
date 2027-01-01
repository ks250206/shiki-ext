"""Loopback SCPI emulator. Only the two local TCP connections in the example policy are used."""

import socket
import subprocess
from pathlib import Path

app = Path(__file__).resolve().parents[1] / "lab/examples/scpi"
with socket.socket() as server:
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 18753))
    server.settimeout(60)
    server.listen(2)
    cmd = ["shiki", "run", str(app), "--policy", str(app / "policy.json")]
    with subprocess.Popen(cmd) as child:
        try:
            with server.accept()[0] as control, server.accept()[0] as stop:
                control.settimeout(10)
                stop.settimeout(10)
                with control.makefile("rb") as commands, stop.makefile(
                    "rb"
                ) as shutdown:
                    for target in (1, 2, 3):
                        verb, val = commands.readline().split()
                        assert verb == b"VOLT" and float(val) == target
                        assert commands.readline().strip() == b"MEAS:VOLT?"
                        control.sendall(f"{target if target < 3 else 8}\n".encode())
                        if target >= 2:
                            assert shutdown.readline().strip() == b"OUTP OFF"
            assert child.wait(timeout=10) == 0
        finally:
            if child.poll() is None:
                child.kill()
