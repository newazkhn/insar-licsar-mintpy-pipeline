import os
import glob

print('=== Checking all IFG folders ===')
folders = sorted(glob.glob('IFG/*/'))
print(f'Total folders: {len(folders)}')
print()

empty = []
ok = []

for folder in folders:
    unw = glob.glob(os.path.join(folder, '*.geo.unw.tif'))
    cor = glob.glob(os.path.join(folder, '*.geo.cc.tif'))
    name = os.path.basename(folder.rstrip('/\\'))
    
    if len(unw) == 1 and len(cor) == 1:
        ok.append(name)
        print(f'  OK    : {name}')
    elif len(unw) == 0 and len(cor) == 0:
        empty.append(name)
        print(f'  EMPTY : {name}  ← needs download')
    else:
        print(f'  PARTIAL: {name}  unw={len(unw)} cor={len(cor)}')

print()
print(f'Complete: {len(ok)}')
print(f'Empty   : {len(empty)}')
print()
if empty:
    print('Folders that need re-downloading:')
    for e in empty:
        print(f'  {e}')
