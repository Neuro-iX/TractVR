import os
import sys
import time
from collections import Counter

SYSTEM_MODULES = {"ntdll.dll", "kernelbase.dll", "kernel32.dll", "win32u.dll", "ucrtbase.dll", "user32.dll",
                  "vcruntime140.dll", "msvcp140.dll"}
TOP_LINES = 25


def moduleOf(frame):
    return frame.split("+", 1)[0].strip()


def symbolOf(frame):
    parts = frame.split("  ", 1)
    if len(parts) == 2:
        return parts[1].rsplit("+0x", 1)[0].strip()
    return moduleOf(frame)


def leaf(frames):
    for frame in frames:
        if moduleOf(frame).lower() not in SYSTEM_MODULES:
            return f"{moduleOf(frame)}!{symbolOf(frame)}"
    return f"{moduleOf(frames[0])}!{symbolOf(frames[0])}" if frames else "no stack"


def tally(samples):
    leaves, modules, symbols = Counter(), Counter(), Counter()
    for frames in samples:
        leaves[leaf(frames)] += 1
        modules.update({moduleOf(f) for f in frames})
        symbols.update({f"{moduleOf(f)}!{symbolOf(f)}" for f in frames})
    return leaves, modules, symbols


def modulePath(frames):
    path = []
    for frame in reversed(frames):
        module = moduleOf(frame)
        if module.lower() in SYSTEM_MODULES:
            continue
        if not path or path[-1] != module:
            path.append(module)
    return " > ".join(path) if path else "no stack"


def report(samples, seconds, label):
    n = len(samples)
    leaves, modules, symbols = tally(samples)
    paths = Counter(modulePath(frames) for frames in samples)
    lines = [f"Main thread sampled {n} times over {seconds:.1f} s, {label}.",
             "Each line: share of samples, then the time per second it stands for."]
    for title, counter in (("Where the main thread was, first non-system frame", leaves),
                           ("Modules anywhere on the stack", modules),
                           ("Functions anywhere on the stack", symbols),
                           ("Module paths, outermost first", paths)):
        lines.append("")
        lines.append(title)
        for name, count in counter.most_common(TOP_LINES):
            lines.append(f"  {100.0 * count / max(n, 1):5.1f}%  {1000.0 * count / max(n, 1):6.0f} ms/s  {name}")
    return "\n".join(lines) + "\n"


def sample(pid, mainTid, seconds, intervalMs, outPath, label):
    import hang_stack as hs
    process = hs.kernel32.OpenProcess(hs.PROCESS_ACCESS, False, pid)
    if not process:
        return
    hs.dbghelp.SymInitializeW(process, None, True)
    hs.dbghelp.SymRefreshModuleList(process)
    modules = hs._modules(process)
    raw = []
    start = time.perf_counter()
    walkSeconds = 0.0
    while time.perf_counter() - start < seconds:
        began = time.perf_counter()
        raw.append(hs._walk(process, mainTid))
        walkSeconds += time.perf_counter() - began
        time.sleep(intervalMs / 1000.0)
    elapsed = time.perf_counter() - start
    names = {}
    samples = []
    for pcs in raw:
        frames = []
        for pc in pcs:
            if pc not in names:
                names[pc] = hs._describe(process, modules, pc)
            frames.append(names[pc])
        samples.append(frames)
    text = report(samples, elapsed, label)
    text += f"\nThe main thread was paused {1000.0 * walkSeconds / max(len(raw), 1):.2f} ms per sample to read its stack.\n"
    with open(outPath, "w") as out:
        out.write(text)
    with open(os.path.splitext(outPath)[0] + ".stacks.txt", "w") as out:
        for frames in samples:
            out.write("\n".join(frames) + "\n\n")


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sample(int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6])
