"""Read-only Python symbol inventory."""
import argparse
import ast
import os
import json
import tokenize
from pathlib import Path

SKIP={'.git','.venv','venv','build','dist','__pycache__','node_modules'}
DEFS=(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)

def sources(root,errors):
    def failed(error):
        errors.append(str(error).replace(str(root)+'/',''))
    for base,dirs,files in os.walk(root,onerror=failed,followlinks=False):
        folder=Path(base)
        dirs[:]=sorted(d for d in dirs if d not in SKIP and not (folder/d).is_symlink())
        for name in sorted(files):
            path=folder/name
            if name.endswith('.py') and not path.is_symlink() and path.is_file():
                yield path

def unused_imports(tree,relative,lines):
    if relative.name=='__init__.py':
        return
    used={n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load)}
    used.update(n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str))
    for node in tree.body:
        if not isinstance(node,(ast.Import,ast.ImportFrom)) or getattr(node,'module',None)=='__future__':
            continue
        if '# noqa' in lines[node.lineno-1]:continue
        for item in node.names:
            name=item.asname or item.name.split('.')[0]
            if name not in used and name!='*' and item.asname!=item.name:
                yield dict(file=str(relative),line=node.lineno,end=node.end_lineno,name=name,kind='import',
                           preview='\\n'.join(lines[node.lineno-1:min(node.end_lineno,node.lineno+5)]))

def scan(root,imports=False):
    root=Path(root)
    if not root.is_dir():
        raise ValueError('Expected directory')
    refs=set()
    candidates=[]
    errors=[]
    count=0
    findings=[]
    for path in sources(root,errors):
        relative=path.relative_to(root)
        try:
            if path.stat().st_size>8*1024*1024:
                raise ValueError('Файл больше 8 МиБ')
            with tokenize.open(path) as f:
                src=f.read()
            tree=ast.parse(src)
        except (SyntaxError,OSError,UnicodeError,ValueError,RecursionError) as e:
            errors.append(f'{relative}: {e}'.replace(str(root)+'/',''))
            continue
        count+=1
        lines=src.splitlines()
        if imports:findings.extend(unused_imports(tree,relative,lines))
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
    return dict(files=count,errors=errors,candidates=[c for c in candidates if c['name'] not in refs]+findings)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--json',action='store_true')
    p.add_argument('--imports',action='store_true')
    a=p.parse_args()
    try:
        report=scan(a.directory,a.imports)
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
