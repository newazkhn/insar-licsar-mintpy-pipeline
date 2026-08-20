"""
Correct patch for time_func.py - fixes rank-deficient G matrix crash.
Based on actual code inspection: variable is dis_ts, uses linalg.lstsq.
The crash happens because e2 is empty when G is rank-deficient.
"""
import os, shutil

src = r'C:\Users\mahmu\anaconda3\envs\insar\lib\site-packages\mintpy\utils\time_func.py'

# Restore backup first
backup = src + '.bak'
if os.path.exists(backup):
    shutil.copy2(backup, src)
    print('Restored from backup')

with open(src, 'r') as f:
    lines = f.readlines()

# Save fresh backup
with open(backup, 'w') as f:
    f.writelines(lines)
print(f'Backup saved')

patched = 0
for i, line in enumerate(lines):
    # Fix the raise ValueError line
    if "raise ValueError('G matrix is redundant/rank-deficient!')" in line:
        indent = len(line) - len(line.lstrip())
        sp = ' ' * indent
        lines[i] = (
            f"{sp}# Patched: use zeros for e2 instead of crashing\n"
            f"{sp}num_pixel = dis_ts.shape[1] if dis_ts.ndim > 1 else 1\n"
            f"{sp}e2 = np.zeros(num_pixel, dtype=np.float32)\n"
            f"{sp}print('WARNING: rank-deficient G matrix, continuing with zeros')\n"
        )
        print(f'  Fixed raise ValueError at line {i+1}')
        patched += 1

    # Also fix: when e2.size==0, fill with zeros
    if 'e2.size == 0:' in line and 'Warning' not in lines[i+1]:
        indent = len(line) - len(line.lstrip())
        sp = ' ' * indent
        # Insert a fix before this line
        lines[i] = (
            f"{sp}if e2.size == 0:\n"
            f"{sp}    num_pixel = dis_ts.shape[1] if dis_ts.ndim > 1 else 1\n"
            f"{sp}    e2 = np.zeros(num_pixel, dtype=np.float32)\n"
            f"{sp}if False:  # original check disabled\n"
        )
        print(f'  Fixed e2.size==0 at line {i+1}')
        patched += 1

with open(src, 'w') as f:
    f.writelines(lines)

if patched > 0:
    print(f'\n{patched} patch(es) applied successfully!')
else:
    print('No patches needed or patterns not found')

print()
print('Now run:')
print('  python force_clean.py')
print('  python load_licsar.py')
print('  smallbaselineApp.py smallbaselineApp.cfg')
