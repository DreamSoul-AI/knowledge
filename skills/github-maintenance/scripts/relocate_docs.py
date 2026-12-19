"""Plan and apply explicit docs moves using tracked files and link resolution."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import unquote, quote

RECORDS = ('开发记录 Development Record', '运行记录 Run Record', '研究记录 Research Record')
TEXT = {'.md', '.markdown', '.txt', '.json', '.yaml', '.yml', '.toml', '.py', '.js', '.mjs', '.cjs', '.ts', '.tsx', '.html', '.css', '.sh', '.ps1'}
LINK = re.compile(r'(!?\[[^\]\n]*\]\()(<[^>]+>|[^)\n]+)(\))')

def git(repo, *args):
    return subprocess.check_output(['git', '-c', 'safe.directory='+repo.as_posix(), '-C', str(repo), *args])

def tracked(repo):
    return [x.decode('utf-8') for x in git(repo, 'ls-files', '-z').split(b'\0') if x]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def target_for(source, keep):
    p = PurePosixPath(source)
    parts = p.parts
    if len(parts) <= 2 or any(source == k or source.startswith(k.rstrip('/')+'/') for k in keep):
        return source
    if parts[1] == '记录 Records':
        return source
    if parts[1] in RECORDS:
        return str(PurePosixPath('docs', '记录 Records', *parts[1:]))
    # Preserve attachment trees and executable bundles for explicit project review.
    if p.suffix.lower() not in {'.md', '.markdown'}:
        return source
    if p.name.lower() in {'readme.md', 'agents.md', 'agents.override.md'}:
        name = ' '.join(parts[1:-1]) + ' ' + p.name
    else:
        name = p.name
    return str(PurePosixPath('docs', name))

def resolve(repo, source, raw):
    angle=raw.startswith('<') and raw.endswith('>')
    value=raw[1:-1] if angle else raw
    title=''
    m=re.match(r'^(.*?)\s+(["\'].*["\'])$', value)
    if m:
        value,title=m.group(1),' '+m.group(2)
    if re.match(r'^[a-z][a-z0-9+.-]*:|^//|^#',value,re.I):
        return None
    m=re.match(r'^([^#?]*)(.*)$',value)
    pathname,suffix=m.groups()
    if not pathname:
        return None
    absolute=os.path.normpath(os.path.join(str(repo/PurePosixPath(source).parent),unquote(pathname)))
    try:
        rel=Path(absolute).relative_to(repo).as_posix()
    except ValueError:
        return None
    return rel,suffix,title,angle,'%' in pathname

def rewrite(repo, source, destination, text, mapping, directories):
    def replace(match):
        found=resolve(repo,source,match.group(2))
        if not found:
            return match.group(0)
        target,suffix,title,angle,encoded=found
        if source==destination and target not in mapping and target not in directories:
            return match.group(0)
        target=mapping.get(target,directories.get(target,target))
        new=os.path.relpath(repo/target,(repo/destination).parent).replace('\\','/')
        if encoded:
            new=quote(new,safe='/.-_~')
        elif ' ' in new:
            angle=True
        value=new+suffix+title
        if angle:
            value='<'+value+'>'
        return match.group(1)+value+match.group(3)
    return LINK.sub(replace,text)

def link_failures(repo, contents):
    failures=[]
    for source,data in contents.items():
        if not source.lower().endswith(('.md','.markdown')):
            continue
        text=data.decode('utf-8-sig',errors='replace')
        text=re.sub(r'```[\s\S]*?```',lambda m:re.sub(r'[^\n]',' ',m.group(0)),text)
        for m in LINK.finditer(text):
            parsed=resolve(repo,source,m.group(2))
            if parsed and not (repo/parsed[0]).exists():
                failures.append({'source':source,'target':parsed[0],'line':text[:m.start()].count('\n')+1})
    return failures

def plan(args):
    repo=Path(args.repo).resolve()
    names=tracked(repo)
    occupied={n.casefold():n for n in names}
    moves={}
    for source in names:
        if not source.startswith('docs/'):
            continue
        target=target_for(source,args.keep)
        if target==source:
            continue
        if target.casefold() in occupied and occupied[target.casefold()]!=source:
            p=PurePosixPath(source)
            target=str(PurePosixPath('docs',' '.join(p.parts[1:-1])+' '+p.name))
        if target.casefold() in occupied and occupied[target.casefold()]!=source:
            raise ValueError(f'Collision requires explicit resolution: {source} -> {target}')
        occupied[target.casefold()]=source
        moves[source]=target
    docs=[n for n in names if n.startswith('docs/')]
    directories={}
    for old,new in moves.items():
        parent=str(PurePosixPath(old).parent)
        if PurePosixPath(old).name.lower()=='readme.md':
            directories[parent]=new
        elif PurePosixPath(old).parts[1] in RECORDS:
            directories[parent]=str(PurePosixPath(new).parent)
    result={'repo':str(repo),'head':git(repo,'rev-parse','HEAD').decode().strip(),'moves':moves,'directory_links':directories,'hashes':{n:digest((repo/n).read_bytes()) for n in names if (repo/n).is_file()},'kept_nested':[n for n in docs if len(PurePosixPath(n).parts)>2 and n not in moves and not n.startswith('docs/记录 Records/')], 'keep':args.keep}
    Path(args.output).parent.mkdir(parents=True,exist_ok=True)
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'moves':len(moves),'kept':len(result['kept_nested']),'output':args.output},ensure_ascii=False))

def apply(args):
    data=json.loads(Path(args.plan).read_text(encoding='utf-8-sig'))
    repo=Path(data['repo']).resolve()
    if git(repo,'rev-parse','HEAD').decode().strip()!=data['head']:
        raise ValueError('HEAD advanced after planning')
    names=tracked(repo)
    originals={n:(repo/n).read_bytes() for n in names if (repo/n).is_file() and not (repo/n).is_symlink()}
    for n,h in data['hashes'].items():
        if n not in originals or digest(originals[n])!=h:
            raise ValueError('Concurrent change since planning: '+n)
    before=link_failures(repo, originals)
    mapping=data['moves']
    writes={}
    consumers=[]
    for source,raw in originals.items():
        target=mapping.get(source,source)
        result=raw
        if PurePosixPath(source).suffix.lower() in TEXT:
            try:
                text=raw.decode('utf-8')
            except UnicodeDecodeError:
                text=None
            if text is not None:
                changed=rewrite(repo,source,target,text,mapping,data['directory_links'])
                historical=source.startswith(('records/','archive/')) or any(part in RECORDS for part in PurePosixPath(source).parts)
                if not source.lower().endswith(('.md','.markdown')) and not historical:
                    for old,new in sorted(mapping.items(),key=lambda kv:-len(kv[0])):
                        changed=changed.replace(old,new).replace(old.replace('/','\\\\'),new.replace('/','\\\\'))
                if changed!=text:
                    result=changed.encode('utf-8')
                    if not source.startswith('docs/') and not source.lower().endswith('.md'):
                        consumers.append(source)
        if source!=target or result!=raw:
            writes[source]=(target,result)
    # Validate every destination before mutating any file.
    for source,(target,_) in writes.items():
        if source!=target and (repo/target).exists() and target not in mapping:
            raise ValueError('Destination occupied: '+target)
    backup=Path(args.output).with_suffix('.backup')
    backup.mkdir(parents=True,exist_ok=False)
    for source in writes:
        original=backup/source
        original.parent.mkdir(parents=True,exist_ok=True)
        original.write_bytes(originals[source])
    try:
        for source,(target,result) in writes.items():
            dest=repo/target
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(result)
        for source in mapping:
            (repo/source).unlink()
    except Exception:
        for source,(target,_) in writes.items():
            if source!=target and (repo/target).exists():
                (repo/target).unlink()
        for source in writes:
            (repo/source).parent.mkdir(parents=True,exist_ok=True)
            (repo/source).write_bytes(originals[source])
        raise
    contents={mapping.get(n,n):(repo/mapping.get(n,n)).read_bytes() for n in originals}
    after=link_failures(repo,contents)
    expected={(mapping.get(x['source'],x['source']),mapping.get(x['target'],data['directory_links'].get(x['target'],x['target']))) for x in before}
    regressions=[x for x in after if (x['source'],x['target']) not in expected]
    # Remove only empty, ordinary directories within this checkout's docs.
    dirs=sorted([p for p in (repo/'docs').rglob('*') if p.is_dir() and not p.is_symlink()],key=lambda p:len(p.parts),reverse=True)
    for directory in dirs:
        try:
            directory.rmdir()
        except OSError:
            pass
    result={'head':data['head'],'moved':len(mapping),'changed_files':list(writes),'consumer_files':consumers,'baseline_broken':before,'remaining_broken':after,'new_broken':regressions,'kept_nested':data['kept_nested'],'mapping':mapping}
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'moved':len(mapping),'changed':len(writes),'consumers':consumers,'new_broken':len(regressions),'remaining':len(after)},ensure_ascii=False))
    if regressions:
        raise SystemExit(2)

def main():
    parser=argparse.ArgumentParser()
    commands=parser.add_subparsers(dest='command',required=True)
    p=commands.add_parser('plan')
    p.add_argument('--repo',required=True)
    p.add_argument('--output',required=True)
    p.add_argument('--layout',choices=['flat'],default='flat')
    p.add_argument('--keep',action='append',default=[])
    a=commands.add_parser('apply')
    a.add_argument('--plan',required=True)
    a.add_argument('--output',required=True)
    args=parser.parse_args()
    plan(args) if args.command=='plan' else apply(args)

if __name__=='__main__':
    main()
