from hunter import scan
from pathlib import Path

def handle(d):
    root=Path(d.get('root') or 'sample').resolve()
    if d['action']=='preview':
        import tokenize
        path=(root/d['file']).resolve(strict=True)
        if not path.is_file() or path.stat().st_size>8*1024*1024 or not path.is_relative_to(root) or path.suffix!='.py':
            raise ValueError('Недопустимый путь')
        with tokenize.open(path) as f:
            lines=f.read().splitlines()
        start=max(0,d['line']-4)
        return dict(start=start+1,lines=lines[start:min(d['end']+3,start+300)])
    report=scan(root,imports=d.get('imports',False))
    report['root']=str(root)
    return report
