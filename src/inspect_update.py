import hashlib,json,sys,tomllib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'DirtTownGesamt'))
from archive import Archive
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
OLD=Path(r'E:\SteamLibrary\steamapps\common\Dirt Town\TK-Bulldozer-XL-Backup\data.original.pack')
NEW=ROOT/'original-build-27184849'
MOD=ROOT.parent/'DirtTownGesamt/replacement-staging/data.pack'
def sha(b):return hashlib.sha256(b).hexdigest()
def changes(a,b,path=''):
    if a==b:return []
    if isinstance(a,dict) and isinstance(b,dict):
        out=[]
        for k in sorted(a.keys()|b.keys()):
            if k not in a:out.append(dict(path=path+'/'+k,old='<missing>',new=b[k]))
            elif k not in b:out.append(dict(path=path+'/'+k,old=a[k],new='<missing>'))
            else:out+=changes(a[k],b[k],path+'/'+k)
        return out
    if isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        return [v for i,(x,y) in enumerate(zip(a,b)) for v in changes(x,y,path+'/'+str(i))]
    return [dict(path=path,old=a,new=b)]
def main():
    executable=(NEW/'dirttown.exe').read_bytes()
    print('Known archive key occurrences in new EXE:',executable.count(KEY),'file offset:',hex(executable.find(KEY)))
    old,new,mod=Archive(OLD,KEY),Archive(NEW/'data.pack',KEY),Archive(MOD,KEY)
    spec=json.loads((ROOT.parents[1]/'outputs/DirtTown-Komplettpaket/ModManifest.json').read_text())
    rows=[]
    for item in spec['Files']:
        n=item['Name'];a,b,c=old.read(n),mod.read(n),new.read(n)
        row=dict(name=n,game_changed=a!=c,old_sha=sha(a),new_sha=sha(c),mod_sha=sha(b))
        if n.endswith('.toml'):
            row['game_changes']=changes(tomllib.loads(a.decode()),tomllib.loads(c.decode()))
            row['mod_changes']=changes(tomllib.loads(a.decode()),tomllib.loads(b.decode()))
            modpaths={r['path'] for r in row['mod_changes']}
            row['overlaps']=[r for r in row['game_changes'] if r['path'] in modpaths]
        rows.append(row)
    report=dict(old_resources=len(old.entries),new_resources=len(new.entries),removed=sorted(old.entries.keys()-new.entries.keys()),added=sorted(new.entries.keys()-old.entries.keys()),resources=rows)
    (ROOT/'update-diff.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='resources'},indent=2))
    for row in rows:
        if row['game_changed']:
            print(row['name'],'changed; config fields',len(row.get('game_changes',[])),'overlapping',len(row.get('overlaps',[])))
            for change in row.get('game_changes',[]):print(' ',json.dumps(change)[:650])
if __name__=='__main__':main()
