with open('app/page.tsx', encoding='utf-8') as f:
    text = f.read()

import re
subcomps = re.findall(r'function ([A-Z]\w+)', text)
print('Subcomponents in page.tsx:', set(subcomps))
