"""Rules for QNX Neutrino 8.0 real-time hazards. Heuristic, regex/brace based."""
import re
from dataclasses import dataclass

@dataclass
class Finding:
    rule: str
    severity: str
    file: str
    line: int
    message: str

BLOCKING = r"\b(printf|fprintf|malloc|calloc|realloc|free|sleep|usleep|nanosleep|fopen|fread|fwrite|MsgSend\w*|pthread_mutex_lock|sem_wait|std::cout)\s*\("
FUNC_RE = re.compile(r"^[A-Za-z_][\w\s\*]*?\b(\w+)\s*\([^;{)]*\)\s*\{?\s*$")

def _strip(src):
    src = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)

def _functions(lines):
    """Yield (name, start_line, end_line) for top-level function bodies."""
    i = 0
    while i < len(lines):
        m = FUNC_RE.match(lines[i].strip()) if not lines[i].startswith((" ", "\t")) else None
        if m and m.group(1) not in ("if", "while", "for", "switch"):
            j = i
            while j < len(lines) and "{" not in lines[j]:
                j += 1
            depth = 0; k = j
            while k < len(lines):
                depth += lines[k].count("{") - lines[k].count("}")
                if depth <= 0 and "{" in "".join(lines[j:k+1]):
                    break
                k += 1
            yield m.group(1), i, min(k, len(lines)-1)
            i = k + 1
        else:
            i += 1

def check(path, text):
    out = []
    lines = _strip(text).splitlines()
    full = "\n".join(lines)
    def add(rule, sev, ln, msg): out.append(Finding(rule, sev, path, ln, msg))

    # QNX001 priority inversion: mutex without priority-inherit protocol
    has_proto = re.search(r"pthread_mutexattr_setprotocol\s*\([^)]*PTHREAD_PRIO_(INHERIT|PROTECT)", full)
    for n, l in enumerate(lines, 1):
        if re.search(r"\bpthread_mutex_init\s*\(", l):
            if re.search(r"pthread_mutex_init\s*\([^,]+,\s*(NULL|0|nullptr)\s*\)", l) or not has_proto:
                add("QNX001", "error", n, "pthread_mutex_init without PTHREAD_PRIO_INHERIT/PROTECT (pthread_mutexattr_setprotocol): unbounded priority inversion")
        if re.search(r"PTHREAD_MUTEX_INITIALIZER", l):
            add("QNX001", "warning", n, "static PTHREAD_MUTEX_INITIALIZER uses no priority protocol; use pthread_mutexattr_setprotocol(PTHREAD_PRIO_INHERIT)")

    # QNX002 blocking calls inside ISR handlers
    handlers = set()
    for m in re.finditer(r"\bInterrupt(?:Attach|AttachEvent)\s*\([^,]+,\s*(\w+)", full):
        handlers.add(m.group(1))
    # QNX006 handlers hinted by name/signature
    for name, s, e in _functions(lines):
        sig = lines[s]
        is_isr = name in handlers and "InterruptAttachEvent" not in sig
        if is_isr or re.search(r"const\s+struct\s+sigevent\s*\*\s*\w+\s*\(\s*void\s*\*", sig):
            for n in range(s, e + 1):
                if re.search(BLOCKING, lines[n]):
                    add("QNX002", "error", n + 1, f"blocking/non-async-safe call in interrupt handler '{name}'")
    # blocking in high-priority thread (SCHED_FIFO prio >= 50 set via setschedparam / sched_priority)
    if re.search(r"sched_priority\s*=\s*(\d{2,3})", full):
        for m in re.finditer(r"sched_priority\s*=\s*(\d+)", full):
            if int(m.group(1)) >= 50:
                for n, l in enumerate(lines, 1):
                    if re.search(r"\b(sleep|usleep|malloc|printf)\s*\(", l):
                        add("QNX003", "warning", n, f"blocking/allocating call in file with high-priority thread (prio {m.group(1)})")
                break

    # QNX004 MsgSend without TimerTimeout
    for n, l in enumerate(lines, 1):
        if re.search(r"\bMsgSend(v|s|vs|v)?\s*\(", l):
            window = "\n".join(lines[max(0, n-6):n])
            if "TimerTimeout" not in window:
                add("QNX004", "warning", n, "MsgSend without preceding TimerTimeout(): server hang blocks client forever")

    # QNX005 MsgReceive loop missing MsgReply on paths
    for name, s, e in _functions(lines):
        body = "\n".join(lines[s:e+1])
        if re.search(r"\bMsgReceive\w*\s*\(", body):
            recv = len(re.findall(r"\bMsgReceive\w*\s*\(", body))
            rep = len(re.findall(r"\bMsg(Reply\w*|Error)\s*\(", body))
            if rep == 0:
                add("QNX005", "error", s + 1, f"'{name}' calls MsgReceive but never MsgReply/MsgError: clients stay REPLY-blocked")
            else:
                for n in range(s, e + 1):
                    if re.search(r"\b(continue|break)\s*;", lines[n]):
                        prev = "\n".join(lines[max(s, n-4):n])
                        if not re.search(r"Msg(Reply|Error)\w*\s*\(", prev):
                            add("QNX005", "warning", n + 1, f"'{name}': continue/break without MsgReply/MsgError on this path")

    # QNX006 ChannelCreate without flags
    for n, l in enumerate(lines, 1):
        if re.search(r"\bChannelCreate\s*\(\s*0\s*\)", l):
            add("QNX006", "info", n, "ChannelCreate(0): consider _NTO_CHF_DISCONNECT|_NTO_CHF_UNBLOCK|_NTO_CHF_FIXED_PRIORITY to handle client death/unblock and avoid priority skew")

    # QNX007 resmgr misuse
    for n, l in enumerate(lines, 1):
        if re.search(r"\bresmgr_attach\s*\(", l) and not re.search(r"dispatch_create|dpp", full):
            add("QNX007", "error", n, "resmgr_attach without dispatch_create()")
    for name, s, e in _functions(lines):
        if re.search(r"\b(io_read|io_write|io_devctl)\b|_(read|write|devctl)\s*\(\s*resmgr_context_t", lines[s]):
            for n in range(s, e + 1):
                if re.search(r"\b(sleep|usleep|sem_wait|MsgSend\w*)\s*\(", lines[n]):
                    add("QNX007", "warning", n + 1, f"blocking call in resmgr handler '{name}' stalls all clients of the thread pool")
    return sorted(out, key=lambda f: (f.file, f.line))
