# qnx-rtlint

Host-based real-time lint for **QNX SDP 8.0** C/C++ projects. Category: *Developer Tooling & Host Tools* (QNX Global Hackathon).

qnx-rtlint runs on Linux/macOS/Windows (pure Python, no QNX licence needed) and statically scans source that targets QNX Neutrino 8.0 for real-time hazards that normally only show up as field hangs.

## Install and run (host)
```
pip install -e .
qnx-rtlint scan examples/sensor_server --format text   # or json / sarif
pytest
```
Exit code is non-zero when error-level findings exist, so it works as a CI gate (see `.github/workflows/rtlint.yml`, which uploads SARIF to GitHub code scanning).

## Rules (QNX-specific APIs)
| Rule | Detects | QNX APIs |
|---|---|---|
| QNX001 | Priority inversion: mutex without priority protocol | `pthread_mutex_init`, `pthread_mutexattr_setprotocol(PTHREAD_PRIO_INHERIT)` |
| QNX002 | Blocking / non-async-safe calls in interrupt handlers | `InterruptAttach`, `InterruptAttachEvent` |
| QNX003 | malloc/printf/sleep in files with high-priority threads | `pthread_attr_setschedparam` |
| QNX004 | `MsgSend` without a timeout | `MsgSend`, `TimerTimeout` |
| QNX005 | Receive loops that miss `MsgReply` on some paths (clients stay REPLY-blocked) | `MsgReceive`, `MsgReply`, `MsgError` |
| QNX006 | `ChannelCreate(0)` without disconnect/unblock flags | `ChannelCreate`, `_NTO_CHF_*` |
| QNX007 | Resource manager misuse, blocking in handlers | `resmgr_attach`, `dispatch_create` |

## Building the example for QNX 8.0 (target)
`examples/sensor_server/sensor_server.c` is a QNX message-passing server with deliberate bugs. Build with the QNX SDP 8.0 toolchain (`source ~/qnx800/qnxsdp-env.sh`):
```
cd examples/sensor_server
make            # common.mk uses qcc -Vgcc_ntoaarch64le and -Vgcc_ntox86_64
```
Run on a QEMU image of QNX 8.0 (x86_64 or aarch64le) built from the QNX SDP quick-start; copy the binary to the target and start it. The expected lint output is in `examples/REPORT.txt` and `examples/report.sarif` (8 findings).

## Where the QNX link is
- `src/qnx_rtlint/rules.py`: rule functions keyed on MsgSend/MsgReceive/MsgReply, ChannelCreate, TimerTimeout, InterruptAttach*, pthread_mutexattr_setprotocol, resmgr_attach.
- `examples/sensor_server/sensor_server.c`: QNX server using ChannelCreate, MsgReceive, MsgReply, MsgSend, InterruptAttachEvent.
- `examples/sensor_server/common.mk`, `Makefile`: qcc cross build for aarch64le and x86_64.

MIT licensed.
