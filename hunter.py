"""Read-only Python symbol inventory."""
import argparse
import ast
import json
import tokenize
from pathlib import Path

SKIP={'.git','.venv','venv','build','dist','__pycache__','node_modules'}
DEFS=(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)

def scan(root):
    root=Path(root)
    if not root.is_dir():
        raise ValueError('Expected directory')
    refs=set()
    candidates=[]
    errors=[]
    count=0
    for path in sorted(root.rglob('*.py')):
        relative=path.relative_to(root)
        if SKIP.intersection(relative.parts) or any((root/p).is_symlink() for p in (relative,*relative.parents)):
            continue
        try:
            with tokenize.open(path) as f:
                src=f.read()
            tree=ast.parse(src)
        except (SyntaxError,OSError,UnicodeError,ValueError) as e:
            errors.append(f'{relative}: {e}')
            continue
        count+=1
        lines=src.splitlines()
        for node in ast.walk(tree):
            if isinstance(node,ast.Name) and isinstance(node.ctx,ast.Load):
                refs.add(node.id)
            elif isinstance(node,ast.Attribute):
                refs.add(node.attr)
            elif isinstance(node,ast.ImportFrom):
                refs.update(a.name for a in node.names)
            elif isinstance(node,ast.Constant) and isinstance(node.value,str):
                refs.add(node.value)
        for node in tree.body:
            if isinstance(node,DEFS) and not node.decorator_list and not node.name.startswith(('test_','__')):
                start=node.lineno
                candidates.append(dict(file=str(relative),line=start,end=node.end_lineno,
                    name=node.name,kind='class' if isinstance(node,ast.ClassDef) else 'function',preview='\n'.join(lines[start-1:min(start+5,node.end_lineno)])))
    return dict(files=count,errors=errors,candidates=[c for c in candidates if c['name'] not in refs])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--json',action='store_true')
    a=p.parse_args()
    try:
        report=scan(a.directory)
    except ValueError as e:
        p.error(str(e))
    if a.json:
        print(json.dumps(report,ensure_ascii=False,indent=2))
    else:
        print(f"Files {report['files']} | possible unused {len(report['candidates'])}")
        for issue in report['errors']:
            print('Skipped',issue)
        for c in report['candidates']:
            print('\n{file}:{line}-{end}  {name}\n{preview}'.format(**c))
