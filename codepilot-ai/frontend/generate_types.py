with open('app/page.tsx', encoding='utf-8') as f:
    lines = f.readlines()[:558]

content = "".join(lines)
# Find the start of types
start_idx = 0
for i, line in enumerate(lines):
    if line.strip().startswith('type ') or line.strip().startswith('interface '):
        start_idx = i
        break

type_lines = lines[start_idx:]
# Filter out functions
clean_types = []
in_func = False
for line in type_lines:
    if line.strip().startswith('function ') or line.strip().startswith('const '):
        in_func = True
    if in_func:
        if line.strip() == '}':
            in_func = False
        continue
    clean_types.append(line)

with open('lib/types.ts', 'w', encoding='utf-8') as f:
    f.write('// CodePilot AI Frontend Domain Types\n\n')
    for line in clean_types:
        if line.startswith('type ') or line.startswith('interface '):
            f.write('export ' + line)
        else:
            f.write(line)

print('Wrote clean lib/types.ts')
