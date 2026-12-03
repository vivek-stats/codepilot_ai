with open('app/page.tsx', encoding='utf-8') as f:
    lines = f.readlines()[:558]

with open('lib/types.ts', 'w', encoding='utf-8') as f_out:
    f_out.write('// CodePilot AI Frontend Types & Interfaces\n\n')
    for line in lines:
        if line.startswith('type ') or line.startswith('interface ') or line.startswith('export type ') or line.startswith('export interface '):
            if not line.startswith('export '):
                f_out.write('export ' + line)
            else:
                f_out.write(line)
        elif 'type NavSection' in line:
            f_out.write('export ' + line)
        elif line.strip().startswith('}'):
            f_out.write(line)
        elif any(k in line for k in ['?:', ':', ';', '{', '}']) and not line.strip().startswith('function ') and not line.strip().startswith('const '):
            f_out.write(line)

print('Wrote lib/types.ts')
