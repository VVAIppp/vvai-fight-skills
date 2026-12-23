"""随机抽两个人。一次给三对，每一对都沾过同一样东西，身份或文明不同，没写过。

python scripts/draw.py                  抽三对
python scripts/draw.py --keep 项羽       留下项羽，对手重抽
python scripts/draw.py --cross          两个人必须来自不同文明
python scripts/draw.py --on 火           只抽都沾过火的
python scripts/draw.py --type 武将 文人   一个武将对一个文人
python scripts/draw.py --seed 1234      重现某一次抽签
"""
import argparse,csv,itertools,random,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def people():
    with open(ROOT/'assets/人物库.csv',encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    for r in rows:
        r['tags']=dict(x.split('=',1) for x in r['沾过的东西'].split(';'))
    return rows

def used_pairs():
    pairs=set()
    text=(ROOT/'assets/已用清单.md').read_text(encoding='utf-8')
    for line in text.splitlines():
        if re.match(r'\|\s*\d{4}-',line):
            c=[x.strip() for x in line.strip('|').split('|')]
            pairs.add(frozenset(c[2:4]))
    return pairs

def candidates(rows,used,keep=None,cross=False,on=None,kinds=None):
    # 同一样东西沾的人越少，越有意思，抽中的机会越大
    count={}
    for r in rows:
        for t in r['tags']:count[t]=count.get(t,0)+1
    out=[]
    for a,b in itertools.combinations(rows,2):
        if keep and keep not in (a['名字'],b['名字']):continue
        if frozenset((a['名字'],b['名字'])) in used:continue
        if cross and a['文明']==b['文明']:continue
        if kinds and sorted(kinds)!=sorted((a['身份'],b['身份'])):continue
        if a['文明']==b['文明'] and a['身份']==b['身份']:continue
        shared=[t for t in a['tags'] if t in b['tags'] and (not on or t==on)]
        if shared:out.append((a,b,shared,sum(1/count[t] for t in shared)))
    return out

def draw(rows,used,seed,n=3,**kw):
    pool=candidates(rows,used,**kw);rng=random.Random(seed);picked=[];seen=set()
    while pool and len(picked)<n:
        i=rng.choices(range(len(pool)),[p[3] for p in pool])[0]
        a,b,shared,_=pool.pop(i);names={a['名字'],b['名字']}-{kw.get('keep')}
        if names&seen:continue
        seen|=names;picked.append((a,b,shared))
    return picked

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--keep');ap.add_argument('--on');ap.add_argument('--type',nargs=2,metavar=('身份','身份'));ap.add_argument('--cross',action='store_true');ap.add_argument('--seed',type=int)
    o=ap.parse_args();rows=people()
    if o.keep and o.keep not in {r['名字'] for r in rows}:sys.exit('人物库里没有“%s”。先照 references/查人.md 查好，再加进 assets/人物库.csv。'%o.keep)
    if o.type and set(o.type)-{r['身份'] for r in rows}:sys.exit('身份只有这些：'+'、'.join(sorted({r['身份'] for r in rows})))
    seed=o.seed if o.seed is not None else random.SystemRandom().randrange(10000)
    got=draw(rows,used_pairs(),seed,keep=o.keep,cross=o.cross,on=o.on,kinds=o.type)
    if not got:sys.exit('没有符合条件的组合，放宽一点再抽。')
    print('抽签编号 %d（加 --seed %d 可以重现）\n'%(seed,seed))
    for i,(a,b,shared) in enumerate(got,1):
        print('%d. %s（%s，%s） 对 %s（%s，%s）'%(i,a['名字'],a['文明'],a['身份'],b['名字'],b['文明'],b['身份']))
        print('   %s：%s'%(a['名字'],a['凭什么被记住']));print('   %s：%s'%(b['名字'],b['凭什么被记住']))
        for t in shared:print('   都沾过「%s」：%s / %s'%(t,a['tags'][t],b['tags'][t]))
        print()
    print('人物库只是索引，选定以后每一条都要照 references/查人.md 重新核。')
if __name__=='__main__':
    for s in (sys.stdout,sys.stderr):s.reconfigure(encoding='utf-8')
    main()
