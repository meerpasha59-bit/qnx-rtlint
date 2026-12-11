import argparse, json, os, sys
from .rules import check
EXT = (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp")

def scan(root):
    res = []
    paths = [root] if os.path.isfile(root) else [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs]
    for p in sorted(paths):
        if p.endswith(EXT):
            with open(p, errors="replace") as fh:
                res += check(p, fh.read())
    return res

def sarif(fs):
    return {"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
      "runs": [{"tool": {"driver": {"name": "qnx-rtlint", "version": "0.1.0"}},
        "results": [{"ruleId": f.rule, "level": {"error": "error", "warning": "warning"}.get(f.severity, "note"),
          "message": {"text": f.message},
          "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}, "region": {"startLine": f.line}}}]} for f in fs]}]}

def main(argv=None):
    ap = argparse.ArgumentParser(prog="qnx-rtlint", description="Real-time lint for QNX SDP 8.0 projects")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("path"); s.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    s.add_argument("--fail-on", choices=["error", "warning", "never"], default="error")
    a = ap.parse_args(argv)
    fs = scan(a.path)
    if a.format == "json": print(json.dumps([f.__dict__ for f in fs], indent=2))
    elif a.format == "sarif": print(json.dumps(sarif(fs), indent=2))
    else:
        for f in fs: print(f"{f.file}:{f.line}: {f.severity} [{f.rule}] {f.message}")
        print(f"{len(fs)} finding(s)")
    bad = {"error"} if a.fail_on == "error" else {"error", "warning"} if a.fail_on == "warning" else set()
    return 1 if any(f.severity in bad for f in fs) else 0

if __name__ == "__main__":
    sys.exit(main())
