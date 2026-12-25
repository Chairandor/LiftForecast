"""Start native PLE only, then validate fresh exports."""
import subprocess, time, csv
from pathlib import Path
from native_results import main, root
exe=Path(r'G:\Program Files\AnyLogic 8.9 Personal Learning Edition\AnyLogic.exe')
for tag in ('Base','Parity','Zone'):
    d=root/tag
    model=d/('Lift'+tag+'.alp')
    with (d/'scenario.csv').open(encoding='utf-8-sig') as stream:
        cfg=next(csv.DictReader(stream))
    outputs=[d/f"{tag}_{cfg['weekday']}_{cfg['seed']}_{kind}.csv" for kind in ('rides','summary')]
    def stamp(p):
        return p.stat().st_mtime_ns if p.exists() else None
    previous=list(map(stamp,outputs))
    print('Starting',model,flush=True)
    subprocess.Popen([str(exe),'-r',str(model),'Simulation'],cwd=exe.parent)
    print('If PLE does not start automatically, open this file and run Simulation (F7 then F5).')
    start=time.monotonic()
    while not all(stamp(p)!=old and p.exists() and p.stat().st_size for p,old in zip(outputs,previous)):
        if time.monotonic()-start>1800:
            raise TimeoutError('No fresh exports for '+tag+'. Check PLE Problems and Console.')
        time.sleep(3)
    time.sleep(1)
    print(outputs[1].read_text(encoding='utf-8-sig'))
main()
