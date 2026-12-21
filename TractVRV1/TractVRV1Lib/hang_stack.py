import ctypes
import ctypes.wintypes as wt
import os
import sys
import time
from datetime import datetime

PROCESS_ACCESS = 0x0400 | 0x0010 | 0x0040 | 0x00100000
THREAD_ACCESS = 0x0002 | 0x0008 | 0x0040
CONTEXT_FULL = 0x10000B
CONTEXT_SIZE = 1232
CONTEXT_FLAGS_AT = 0x30
CONTEXT_RSP_AT = 0x98
CONTEXT_RBP_AT = 0xA0
CONTEXT_RIP_AT = 0xF8
MACHINE_AMD64 = 0x8664
ADDR_MODE_FLAT = 3
TH32CS_SNAPTHREAD = 0x4
WAIT_TIMEOUT = 0x102
MAX_FRAMES = 48
MAX_CAPTURES = 3
CAPTURE_GAP_S = 15.0
POLL_MS = 1000
STALL_MARK = "Timeout ("
DUMP_EVERY_S = 5.0
DUMPS_BEFORE_CAPTURE = 3

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
dbghelp = ctypes.WinDLL("dbghelp", use_last_error=True)


class ADDRESS64(ctypes.Structure):
    _fields_ = [("Offset", ctypes.c_uint64), ("Segment", ctypes.c_uint16), ("Mode", ctypes.c_int)]


class STACKFRAME64(ctypes.Structure):
    _fields_ = [("AddrPC", ADDRESS64), ("AddrReturn", ADDRESS64), ("AddrFrame", ADDRESS64),
                ("AddrStack", ADDRESS64), ("AddrBStore", ADDRESS64), ("FuncTableEntry", ctypes.c_void_p),
                ("Params", ctypes.c_uint64 * 4), ("Far", wt.BOOL), ("Virtual", wt.BOOL),
                ("Reserved", ctypes.c_uint64 * 3), ("KdHelp", ctypes.c_uint64 * 64)]


class SYMBOL_INFOW(ctypes.Structure):
    _fields_ = [("SizeOfStruct", wt.ULONG), ("TypeIndex", wt.ULONG), ("Reserved", ctypes.c_uint64 * 2),
                ("Index", wt.ULONG), ("Size", wt.ULONG), ("ModBase", ctypes.c_uint64), ("Flags", wt.ULONG),
                ("Value", ctypes.c_uint64), ("Address", ctypes.c_uint64), ("Register", wt.ULONG),
                ("Scope", wt.ULONG), ("Tag", wt.ULONG), ("NameLen", wt.ULONG), ("MaxNameLen", wt.ULONG),
                ("Name", ctypes.c_wchar * 512)]


class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ThreadID", wt.DWORD),
                ("th32OwnerProcessID", wt.DWORD), ("tpBasePri", wt.LONG), ("tpDeltaPri", wt.LONG),
                ("dwFlags", wt.DWORD)]


class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", wt.DWORD), ("EntryPoint", ctypes.c_void_p)]


kernel32.OpenProcess.restype = ctypes.c_void_p
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenThread.restype = ctypes.c_void_p
kernel32.OpenThread.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.SuspendThread.argtypes = [ctypes.c_void_p]
kernel32.ResumeThread.argtypes = [ctypes.c_void_p]
kernel32.GetThreadContext.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, wt.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
kernel32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
kernel32.Thread32First.argtypes = [ctypes.c_void_p, ctypes.POINTER(THREADENTRY32)]
kernel32.Thread32Next.argtypes = [ctypes.c_void_p, ctypes.POINTER(THREADENTRY32)]
psapi.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wt.DWORD,
                                       ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleBaseNameW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wt.LPWSTR, wt.DWORD]
psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MODULEINFO), wt.DWORD]
dbghelp.SymInitializeW.argtypes = [ctypes.c_void_p, wt.LPCWSTR, wt.BOOL]
dbghelp.SymRefreshModuleList.argtypes = [ctypes.c_void_p]
dbghelp.SymFromAddrW.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64),
                                 ctypes.POINTER(SYMBOL_INFOW)]
dbghelp.StackWalk64.argtypes = [wt.DWORD, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(STACKFRAME64),
                                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
FUNCTION_TABLE_ACCESS = ctypes.cast(dbghelp.SymFunctionTableAccess64, ctypes.c_void_p)
GET_MODULE_BASE = ctypes.cast(dbghelp.SymGetModuleBase64, ctypes.c_void_p)


def _modules(process):
    needed = wt.DWORD()
    psapi.EnumProcessModulesEx(process, None, 0, ctypes.byref(needed), 3)
    handles = (ctypes.c_void_p * (needed.value // ctypes.sizeof(ctypes.c_void_p)))()
    psapi.EnumProcessModulesEx(process, handles, ctypes.sizeof(handles), ctypes.byref(needed), 3)
    modules = []
    for handle in handles:
        if not handle:
            continue
        info = MODULEINFO()
        name = ctypes.create_unicode_buffer(260)
        psapi.GetModuleInformation(process, handle, ctypes.byref(info), ctypes.sizeof(info))
        psapi.GetModuleBaseNameW(process, handle, name, 260)
        modules.append((info.lpBaseOfDll or 0, info.SizeOfImage, name.value))
    return modules


def _threadIds(pid):
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    entry = THREADENTRY32()
    entry.dwSize = ctypes.sizeof(entry)
    ids = []
    ok = kernel32.Thread32First(snapshot, ctypes.byref(entry))
    while ok:
        if entry.th32OwnerProcessID == pid:
            ids.append(entry.th32ThreadID)
        ok = kernel32.Thread32Next(snapshot, ctypes.byref(entry))
    kernel32.CloseHandle(snapshot)
    return ids


def _walk(process, tid):
    thread = kernel32.OpenThread(THREAD_ACCESS, False, tid)
    if not thread:
        return []
    buffer = ctypes.create_string_buffer(CONTEXT_SIZE + 16)
    context = (ctypes.addressof(buffer) + 15) & ~15
    ctypes.c_uint32.from_address(context + CONTEXT_FLAGS_AT).value = CONTEXT_FULL
    pcs = []
    kernel32.SuspendThread(thread)
    try:
        if kernel32.GetThreadContext(thread, context):
            frame = STACKFRAME64()
            for address, offset in ((frame.AddrPC, CONTEXT_RIP_AT), (frame.AddrFrame, CONTEXT_RBP_AT),
                                    (frame.AddrStack, CONTEXT_RSP_AT)):
                address.Offset = ctypes.c_uint64.from_address(context + offset).value
                address.Mode = ADDR_MODE_FLAT
            for _ in range(MAX_FRAMES):
                if not dbghelp.StackWalk64(MACHINE_AMD64, process, thread, ctypes.byref(frame), context, None,
                                           FUNCTION_TABLE_ACCESS, GET_MODULE_BASE, None):
                    break
                if not frame.AddrPC.Offset:
                    break
                pcs.append(frame.AddrPC.Offset)
    finally:
        kernel32.ResumeThread(thread)
        kernel32.CloseHandle(thread)
    return pcs


def _describe(process, modules, pc):
    module = next((m for m in modules if m[0] <= pc < m[0] + m[1]), None)
    where = f"{module[2]}+0x{pc - module[0]:x}" if module else f"0x{pc:x}"
    symbol = SYMBOL_INFOW()
    symbol.SizeOfStruct = 88
    symbol.MaxNameLen = 512
    displacement = ctypes.c_uint64()
    if dbghelp.SymFromAddrW(process, pc, ctypes.byref(displacement), ctypes.byref(symbol)):
        where += f"  {symbol.Name}+0x{displacement.value:x}"
    return where


def capture(process, pid, mainTid, path):
    dbghelp.SymRefreshModuleList(process)
    modules = _modules(process)
    tids = _threadIds(pid)
    tids.sort(key=lambda t: t != mainTid)
    with open(path, "w") as out:
        out.write(f"Native stacks of process {pid} at {datetime.now():%H:%M:%S}, main thread {mainTid} first\n")
        for tid in tids:
            out.write(f"\nThread {tid}{' (main)' if tid == mainTid else ''}\n")
            for pc in _walk(process, tid):
                out.write(f"  {_describe(process, modules, pc)}\n")


class StallRun:
    def __init__(self, dumpEvery=DUMP_EVERY_S, dumpsBeforeCapture=DUMPS_BEFORE_CAPTURE):
        self.dumpEvery = dumpEvery
        self.dumpsBeforeCapture = dumpsBeforeCapture
        self.seen = 0
        self.runDumps = 0
        self.lastDumpAt = None

    def sustained(self, dumps, now):
        if dumps > self.seen:
            if self.lastDumpAt is None or now - self.lastDumpAt > 1.5 * self.dumpEvery:
                self.runDumps = 0
            self.runDumps += dumps - self.seen
            self.lastDumpAt = now
        elif self.lastDumpAt is not None and now - self.lastDumpAt > 1.5 * self.dumpEvery:
            self.runDumps = 0
        self.seen = dumps
        return self.runDumps >= self.dumpsBeforeCapture


def watch(pid, mainTid, freezeLog, outDir):
    process = kernel32.OpenProcess(PROCESS_ACCESS, False, pid)
    if not process:
        return
    dbghelp.SymInitializeW(process, None, True)
    run, captures, lastAt = StallRun(), 0, float("-inf")
    while kernel32.WaitForSingleObject(process, POLL_MS) == WAIT_TIMEOUT:
        try:
            with open(freezeLog) as f:
                dumps = f.read().count(STALL_MARK)
        except OSError:
            return
        now = time.monotonic()
        if run.sustained(dumps, now) and captures < MAX_CAPTURES and now - lastAt >= CAPTURE_GAP_S:
            capture(process, pid, mainTid, os.path.join(outDir, f"TractVR_native_stack_{datetime.now():%Y%m%d_%H%M%S}.txt"))
            captures, lastAt = captures + 1, now


if __name__ == "__main__":
    watch(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4])
