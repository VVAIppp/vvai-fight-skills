"""Lay out director boards for people to read. No network calls.

模型提示词不从这里生成，单独按 references/prompt-writing.md 写，再用 lint_prompt.py 检查。
"""
from validate import check,read
from fractions import Fraction
import sys,re
from pathlib import Path

def render(p):
    check(p)
    rate=Fraction(str(p['fps']))
    def t(f):return '%05.2f'%float(f/rate)
    def tc(f):
        m=f//(rate*60)
        return '%02d:%05.2f'%(m,float(f/rate-60*m))
    def ref(ids):return '。'.join(k+' '+p['refs'][k] for k in dict.fromkeys(ids)) or '依文字设定'
    def row(*x):return '| '+' | '.join(str(s).replace('|','／').replace('\n',' ') for s in x)+' |'
    def title(*x):return [row(*x),row(*['---']*len(x))]
    L=['# '+p['title'],'']
    L+=['## A　全局导演规划','',p['plan'],'',f"{tc(p['frames'])} · {len(p['segments'])} 段 · {rate} fps · 从零计帧，入含出不含，显示秒四舍五入。",'',p['style'],p['lock'],'',ref(p['refs']),'',p.get('notes',''),'']
    for i,g in enumerate(p['segments'],1):
        a,b=g['a'],g['b']
        shots=g['shots']
        def sub(x):return t(x-a)
        def both(s):return tc(s['a'])+'–'+tc(s['b'])+' / '+sub(max(s['a'],a))+'–'+sub(min(s['b'],b))
        def cues(s):return [x for x in p['cues'] if x['a']<s['b'] and x['b']>s['a']]
        def sig(x):return x['speaker']+'「'+x['text']+'」'
        def key(j):return f'{i:02}.{j:02}'
        L += [f"## B{i:02}　{tc(a)}–{tc(b)}",'']
        L+=['### 段落导演设计','',g['goal'],'',g['arc'],'','记忆点 · '+g['memory'],'','首画 · '+g['start'],'','收画 · '+g['end'],'','### 诗词与音画同步表','',p['sound']+' '+p.get('timing',''),'']
        if cues(g):
            L+=title('全片 / 段内','原声','起字秒（全片）与气口','原意 → 战术','预动、触发与回响（全片秒）','经过镜号')
            for x in cues(g):
                marks=' '.join(c+t(f) for c,f in zip(re.sub(r'[^\w]','',x['text']),x['beats']))
                L.append(row(both(x),sig(x),marks+' '+x['voice'],x['idea']+' → '+x['tactic'],x['sync'],'、'.join(key(j) for j,s in enumerate(shots,1) if x in cues(s))))
        L+=['','### 专业分镜执行表','','入画承接上镜的出画姿态，先读同号两行。','']+title('镜号','全片 / 段内','秒 · 帧区间','攻防与目的','参考','机位、速度、焦点与构图','关键姿势、力路、接触、材质与环境')
        for j,s in enumerate(shots,1):
            L.append(row(key(j),both(s),t(s['b']-s['a'])+f" · {s['a']}–{s['b']}",s['why'],' '.join(s['use']) or '文字',s['camera'],s['motion']))
        L+=['']+title('镜号','台词所属','声音','接触与后期（全片帧）','尾画关键帧','切口与去向')
        for j,s in enumerate(shots,1):
            L.append(row(key(j),' '.join(map(sig,cues(s))) or '—',s['sound'],s['post'],s['out'],s['link']))
        L+=['','### 跨段落状态记录','',g['end'],'',g['carry'],'']
    return '\n'.join(L).strip()+'\n'
if __name__=='__main__':
    Path(sys.argv[2]).write_text(render(read(sys.argv[1])),encoding='utf-8')
