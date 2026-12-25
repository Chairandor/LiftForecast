from pathlib import Path
import subprocess, shutil, hashlib, json
root=Path(__file__).resolve().parent
src=root/'comparison'/'full-system'
dst=root/'comparison'/'uptodate'
ref='a4ec09ccd29c48baee47b8a745217f01018d8ab8'
assert (src/'SOURCE_COMMIT.txt').read_text().strip()==ref
settings={'Off':('Base',False,False,False),'Screens':('Base',True,True,False),'Phone':('Base',False,False,True),'Base':('Base',True,True,True),'Parity':('Parity',True,True,True),'Zone':('Zone',True,True,True)}
inputs=['scenario.csv','periods.csv','residence.csv','timetable.csv','3d/liftforecast-resident.dae']
for name,(policy,big,small,mobile) in settings.items():
    d=dst/name
    d.mkdir(parents=True,exist_ok=True)
    s=src/policy
    model=(s/f'Full{policy}.alp').read_text(encoding='utf-8')
    for field,setting in [('publicScreenDecisions',big),('smallScreenDecisions',small),('phoneDecisions',mobile)]:
        old=f'private boolean {field} = true;'
        assert model.count(old)==1
        model=model.replace(old,f'private boolean {field} = {str(setting).lower()};')
    model=model.replace(f'Full{policy}',f'Latest{name}').replace(f'full_{policy.lower()}',f'latest_{name.lower()}')
    (d/f'Latest{name}.alp').write_text(model,encoding='utf-8',newline='\n')
    for f in inputs:
        p=d/f
        p.parent.mkdir(parents=True,exist_ok=True)
        data=subprocess.check_output(['git','show',f'{ref}:{f}'],cwd=root)
        assert data==(s/f).read_bytes()
        p.write_bytes(data)
    if (s/'miniprogram').exists():
        shutil.copytree(s/'miniprogram',d/'miniprogram',dirs_exist_ok=True)
        for p in (d/'miniprogram').rglob('*'):
            if p.is_file() and p.suffix in ('.py','.md','.js','.json','.wxml','.wxss'):
                a=p.read_text(encoding='utf-8-sig'); b=a.replace(f'Full{policy}.alp',f'Latest{name}.alp')
                if a!=b:p.write_text(b,encoding='utf-8')
    print(name,policy,big,small,mobile)
(dst/'manifest.json').write_text(json.dumps({'source_commit':ref,'settings':settings,'input_sha256':{f:hashlib.sha256((dst/'Base'/f).read_bytes()).hexdigest() for f in inputs}},indent=2),encoding='utf-8')

