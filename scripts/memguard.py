"""The Mac's own number for this process, GPU memory included (phys_footprint). RSS misses GPU memory: on 2026-12-31 it read under 2 GB while the process held 18."""
import ctypes,os,sys
_l=ctypes.CDLL('/usr/lib/libproc.dylib') if sys.platform=='darwin' else None
def footprint_gb():
    if _l is None: return int(open('/proc/self/statm').read().split()[1])*os.sysconf('SC_PAGE_SIZE')/1e9
    b=(ctypes.c_uint64*64)()                      # rusage_info_v2: 16-byte uuid, then uint64 fields; ri_phys_footprint is the 8th
    if _l.proc_pid_rusage(os.getpid(),2,ctypes.byref(b))!=0: return float('inf')
    return b[2+7]/1e9
def check(limit=4.0):
    g=footprint_gb()
    if g>limit: print(f'MEMORY STOP {g:.1f} GB over {limit}',flush=True); sys.exit(9)
    return g
