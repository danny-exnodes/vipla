"""guard.py <GB> <command...>: run a command below normal priority; stop its whole process tree if it uses more than GB."""
import sys, time, subprocess, psutil
lim = float(sys.argv[1]) * 2**30
p = psutil.Popen(sys.argv[2:], creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
peak = 0; seen = {}
while p.poll() is None:
    try:
        for c in [p] + p.children(recursive=True): seen[c.pid] = c
    except psutil.Error: pass
    use = 0
    for pid, c in list(seen.items()):
        try: use += c.memory_info().private if c.is_running() else 0
        except psutil.Error: seen.pop(pid)
    peak = max(peak, use)
    if use > lim:
        for c in seen.values():
            try: c.kill()
            except psutil.Error: pass
        print(f"GUARD: stopped at {use/2**30:.1f} GB (limit {sys.argv[1]})", file=sys.stderr); sys.exit(99)
    time.sleep(0.5)
print(f"GUARD: peak {peak/2**30:.1f} GB", file=sys.stderr); sys.exit(p.returncode)
