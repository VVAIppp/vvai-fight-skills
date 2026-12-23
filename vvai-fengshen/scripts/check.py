"""检查对决剧本。python scripts/check.py 剧本.md   有错误时退出码为 1。"""
import re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
ENDINGS=['换手','没打完','成全','看懂','赢了却孤单','一起毁掉']
TRUST=['正史','考古实物','古人转述','传说','本人作品','没核到']
SPECIAL={'近身','余波'}
MAX_CHARS=90      # 45 秒念白上限
MAX_IDLE=15       # 一个人最多多少秒不动手
MAX_DENSITY=40    # 每秒描写字数，超过就拍不下（燃版提示词最密的一镜 45）
MAX_AVG=24        # 全片平均每秒描写字数，超过提示词就装不下（示例 19）
MIN_CLASH=14      # 每 45 秒近身小节最少多少秒（燃版写了 15 和 14，成片兵器相碰约 7 和 5.5）
MAX_REST=8        # 每 45 秒余波最多多少秒
FIRST_HIT=3       # 几秒内要交手
MIN_ACT=1.2       # 近身每秒最少几个动作字
ACT='劈砍斩扎刺戳扫挑削抡砸撞踹踢顶架挡格拨攥拽抓掀甩掷摔跃跳翻钻滑扑拧冲'
VAGUE='激烈|激战|鏖战|缠斗|大战|难解难分|难分难解|不分上下|[数几]十(?:个)?回合|你来我往'
BLOCKED='血|伤疤|旧疤|自刎|自尽|尸|断头|孩子|少年|投江|跳江'

def han(s):return len(re.findall(r'[\u4e00-\u9fff]',s))
def norm(s):return re.sub(r'[^\u4e00-\u9fffA-Za-z0-9]','',s)
def sec(s):
    m=re.search(r'(\d\d):(\d\d)',s);return int(m[1])*60+int(m[2]) if m else None
def clock(n):return '%02d:%02d'%divmod(n,60)
def section(text,name):
    m=re.search(r'^## '+re.escape(name)+r'[^\n]*\n(.*?)(?=^## |\Z)',text,re.M|re.S);return m[1] if m else ''
def table(text):
    rows=[[c.strip() for c in l.strip().strip('|').split('|')] for l in text.splitlines() if l.strip().startswith('|')]
    return [r for r in rows[1:] if not re.fullmatch(r'[-: ]*',''.join(r))]

def parse(text):
    head=re.search(r'^# .*?｜\s*(.+?)\s*对\s*(.+?)\s*$',text,re.M)
    cast=[head[1],head[2]] if head else []
    segs=[]
    for m in re.finditer(r'^### (\d\d:\d\d)\s*[–—-]\s*(\d\d:\d\d)\s*(.*?)\n(.*?)(?=^##|\Z)',text,re.M|re.S):
        s=dict(a=sec(m[1]),b=sec(m[2]),title=m[3].strip(),who=[],move=None,say='',body=[])
        for line in m[4].splitlines():
            k=re.match(r'\*\*(.+?)\*\*[\s　]+(.+)$',line.strip())
            if k and not s['who']:
                s['who']=[c for c in cast if c in k[1]] or [k[1]];rest=k[2]
                mv=re.match(r'〔(.+?)〕\s*(.*)$',rest)
                if mv:s['move']=mv[1];rest=mv[2]
                sp=re.match(r'('+'|'.join(map(re.escape,cast))+r')[：:]\s*(“.*)$',rest) if cast else None
                s['speaker']=sp[1] if sp else (s['who'][0] if len(s['who'])==1 else None)
                s['say']=(sp[2] if sp else rest).strip(' “”')
            elif line.strip():s['body'].append(line.strip())
        s['text']='\n'.join(s['body']);segs.append(s)
    return cast,segs

def bare(s):return re.sub(r'（未定稿）','',s).strip()
def used(title=None):
    """读已用清单，去掉这一部自己登记的那几行。"""
    t=(ROOT/'assets/已用清单.md').read_text(encoding='utf-8')
    duels=[r for r in table(section(t,'对决')) if len(r)>5 and bare(r[1])!=title]
    lines=[]
    for l in t.splitlines():
        m=re.match(r'- (.+?)：(.+)$',l)
        if m and m[1].split('，')[0]==title:continue
        if m and l not in section(t,'用过的大东西和招'):lines+=[norm(x) for x in m[2].split('，')]
    return duels,[x for x in lines if len(x)>=4]

def check(text):
    err=[];warn=[];cast,segs=parse(text)
    if len(cast)!=2:return ['标题认不出两个人，要写成“# 封神 · 片名　｜　甲 对 乙”'],warn,{}
    if not segs:return ['没有找到带时间的小节，要写成“### 00:00–00:10　小标题”'],warn,{}
    # 时间
    if segs[0]['a']!=0:err.append('第一段没有从 00:00 开始')
    for p,q in zip(segs,segs[1:]):
        if p['b']!=q['a']:err.append('%s 收，下一段 %s 起，时间没接上'%(clock(p['b']),clock(q['a'])))
    total=segs[-1]['b']
    for s in segs:
        if s['b']<=s['a']:err.append('%s 这一段时间是倒的'%clock(s['a']))
    for cut in range(45,total,45):
        if not any(s['b']==cut for s in segs):err.append('没有一段正好在 %s 收，上下篇切不开'%clock(cut))
    if total%45:warn.append('总长 %d 秒，不是 45 的倍数'%total)
    # 开头几项
    for k in ['争什么','战场','结尾','谁失去什么']:
        if not re.search(r'\*\*'+k+r'\*\*[：:]\s*[^<\s]',text):err.append('开头缺“%s”'%k)
    end=re.search(r'\*\*结尾\*\*[：:]\s*(\S+)',text);ending=next((e for e in ENDINGS if end and e in end[1]),None)
    if end and not ending:err.append('结尾“%s”不在六种里'%end[1])
    # 出招
    moves=[]
    for s in segs:
        if not s['who']:warn.append('%s 没写是谁的招（没有新招就写〔余波〕）'%clock(s['a']));continue
        for w in s['who']:
            if s['say'] and not s['speaker']:err.append('%s 两个人的小节里有台词，没写是谁说的'%clock(s['a']));break
            if w not in cast:err.append('%s 出招的“%s”不是这两个人'%(clock(s['a']),w))
        if s['move'] not in SPECIAL and len(s['who'])==1:moves.append(s)
    cnt={c:sum(m['who'][0]==c for m in moves) for c in cast}
    if abs(cnt[cast[0]]-cnt[cast[1]])>1:err.append('出招次数差太多：'+'，'.join('%s %d 次'%x for x in cnt.items()))
    for p,q in zip(moves,moves[1:]):
        if p['who']==q['who'] and not any(s['move']=='近身' and p['a']<s['a']<q['a'] for s in segs):warn.append('%s 连出两招（%s、%s）'%(p['who'][0],clock(p['a']),clock(q['a'])))
    for c in cast:
        last=0
        for s in segs+[dict(a=total,b=total,who=[c],move='',text='')]:
            if c in s['who']:
                if s['a']-last>MAX_IDLE:warn.append('%s 从 %s 到 %s 有 %d 秒没出手，看看正文里他有没有在动'%(c,clock(last),clock(s['a']),s['a']-last))
                last=s['b']
    halves=[(k,min(k+45,total)) for k in range(0,total,45)]
    for a,b in halves:
        part=[s for s in segs if a<=s['a']<b]
        n=sum(han(s['say']) for s in part)
        if n>MAX_CHARS:err.append('%s 到 %s 念白 %d 字，超过 %d'%(clock(a),clock(b),n,MAX_CHARS))
        elif n>62:warn.append('%s 到 %s 念白 %d 字，跑通过的最多 62 字'%(clock(a),clock(b),n))
    # 燃不燃
    near=[s for s in segs if s['move']=='近身'];dur=lambda x:sum(s['b']-s['a'] for s in x)
    if not near or near[0]['a']>FIRST_HIT:err.append('开场 %d 秒内没有交手，第一段要写成〔近身〕'%FIRST_HIT)
    clash=[];rest=[]
    for a,b in halves:
        n=[s for s in near if a<=s['a']<b];r=[s for s in segs if s['move']=='余波' and a<=s['a']<b]
        clash.append(dur(n));rest.append(dur(r));need=round((b-a)*MIN_CLASH/45)
        if dur(n)<need:err.append('%s 到 %s 近身只有 %d 秒，至少 %d 秒'%(clock(a),clock(b),dur(n),need))
        elif len(n)<2 and b-a>=45:warn.append('%s 到 %s 近身只有一段，拆成两段，换两种打法'%(clock(a),clock(b)))
        if dur(r)>MAX_REST:err.append('%s 到 %s 余波有 %d 秒，最多 %d 秒'%(clock(a),clock(b),dur(r),MAX_REST))
    for s in near:
        act=len(re.findall('['+ACT+']',s['text']))/max(1,s['b']-s['a'])
        if act<MIN_ACT:warn.append('%s 近身写虚了，每秒只有 %.1f 个动作，写清谁拿什么打、对方拿什么接'%(clock(s['a']),act))
        for c in cast:
            if c not in s['text']:warn.append('%s 近身里没写%s在做什么'%(clock(s['a']),c))
    for s in moves:
        if s['b']-s['a']>10:warn.append('%s 这一招有 %d 秒，拖长了，拆开或者插一段近身'%(clock(s['a']),s['b']-s['a']))
    for s in segs:
        for m in re.finditer(VAGUE,s['text']):warn.append('%s “%s”太虚，模型不知道画什么，改成一招一招'%(clock(s['a']),m[0]))
        for m in re.finditer(r'(?:剑|刀|枪|戟|矛|笔杆|兵器)[^，。！？\n]{0,6}弯(?!腰|身|下腰)',s['text']):warn.append('%s 兵器写弯了，拍出来直剑会变弯刀：%s'%(clock(s['a']),m[0]))
    for w in BLOCKED.split('|'):
        at=[clock(s['a']) for s in segs if w in s['text']]
        if at:warn.append('“%s”可能被审核拦（%s），改法见 references/定局.md 第三节'%(w,'、'.join(at)))
    # 密度和比喻
    avg=sum(han(s['text']) for s in segs)/max(1,total)
    if avg>MAX_AVG:warn.append('全片平均每秒 %.0f 个字，写提示词时装不下，压到 %d 个字以内，先删写景和过场，不删对招'%(avg,total*MAX_AVG))
    for s in segs:
        d=han(s['text'])/max(1,s['b']-s['a'])
        if d>MAX_DENSITY:warn.append('%s 每秒 %.0f 个字，动作可能塞多了'%(clock(s['a']),d))
        for m in re.finditer(r'[^，。！？\n]*(?:仿佛|宛如|如同|好像|像是|像一|像极)[^，。！？\n]*',s['text']):
            warn.append('%s 有比喻，会被照着画：%s'%(clock(s['a']),m[0]))
    # 四段情绪
    emo=table(section(text,'四段情绪'))
    for k in ['亮神威','硬碰','露底','了结']:
        if not any(r and r[0]==k for r in emo):err.append('四段情绪缺“%s”'%k)
    shown=' '.join(r[2] for r in emo if len(r)>2 and r[0]=='露底')
    for c in cast:
        if c not in shown:err.append('%s 没有露底'%c)
    # 进场表
    props=table(section(text,'进场表'))
    if not props:err.append('没有进场表')
    for r in props:
        if len(r)<5 or not all(r[:5]):err.append('进场表有空格：'+' | '.join(r));continue
        names=[x.strip() for x in re.split('[/／]',r[0])];t_in=sec(r[1]);t_out=sec(r[3])
        hit=[s for s in segs if any(n in s['text'] or n in s['title'] for n in names)]
        if t_in is None:err.append('“%s”的进场时间写得不对'%r[0]);continue
        if not hit:err.append('进场表里的“%s”，正文里找不到'%r[0]);continue
        if hit[0]['b']<=t_in or hit[0]['a']>t_in:
            err.append('“%s”表上写 %s 进场，正文第一次出现在 %s 那一段'%(r[0],clock(t_in),clock(hit[0]['a'])))
        if t_out is not None:
            late=[s for s in hit if s['a']>t_out]
            if late:warn.append('“%s” %s 已经毁了，%s 又提到，确认说的是残片'%(r[0],clock(t_out),clock(late[0]['a'])))
        t_use=sec(r[2])
        if t_use is not None and t_use-t_in<5 and t_in>5 and t_out!=t_in:warn.append('“%s”进场不到 5 秒就用，来得太急'%r[0])
    # 出处
    src=table(section(text,'出处'));keys=[norm(r[0]) for r in src]
    for r in src:
        if len(r)<4 or not all(r[:4]):err.append('出处表有空格：'+' | '.join(r));continue
        if '讹传' in r[3]:err.append('“%s”是讹传，不能用'%r[0])
        elif not any(x in r[3] for x in TRUST):err.append('“%s”的可信度写成了“%s”'%(r[0],r[3]))
        if '没核到' in r[3]:warn.append('“%s”还没核到出处'%r[0])
    for s in segs:
        for what in [None if s['move'] in SPECIAL else s['move'],s['say']]:
            k=norm(what or '')
            if k and not any(k in x or x in k for x in keys if x):err.append('“%s”没写出处'%what)
    # 用过的
    m=re.search(r'·\s*(.+?)\s*｜',text);title=m[1] if m else None
    duels,old=used(title)
    for s in segs:
        k=norm(s['say'])
        for o in old:
            if o in k:warn.append('“%s”以前用过'%o)
    for r in duels:
        if {r[2],r[3]}==set(cast):warn.append('这两个人打过了：'+r[1])
    if duels and ending and duels[-1][5]==ending:warn.append('结尾“%s”和《%s》一样'%(ending,duels[-1][1]))
    info={'总长':total,'每篇近身秒数':clash,'每篇余波秒数':rest,'招数':len(moves),'出招':cnt,'念白':[sum(han(s['say']) for s in segs if a<=s['a']<b) for a,b in halves],
          '描写字数':sum(han(s['text']) for s in segs),'结尾':ending}
    return err,warn,info

def main():
    if len(sys.argv)!=2:sys.exit(__doc__)
    err,warn,info=check(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    print('，'.join('%s %s'%x for x in info.items()))
    for e in err:print('错误：'+e)
    for w in warn:print('提醒：'+w)
    print('%d 个错误，%d 条提醒'%(len(err),len(warn)))
    sys.exit(bool(err))
if __name__=='__main__':
    for s in (sys.stdout,sys.stderr):s.reconfigure(encoding='utf-8')
    main()
