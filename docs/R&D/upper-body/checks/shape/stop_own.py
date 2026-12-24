import psutil,sys
for m in [p for p in psutil.process_iter(['cmdline','name']) if p.info['cmdline'] and any(sys.argv[1] in c for c in p.info['cmdline'][1:2]) and 'python' in p.info['name'].lower()]:
    try:
        for c in m.children(recursive=True): c.kill()
        m.kill()
    except psutil.NoSuchProcess: pass
