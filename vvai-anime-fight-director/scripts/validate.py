"""Check an authored plan. Frame numbers are zero-based, end exclusive."""
import json,sys,re
from fractions import Fraction
from pathlib import Path

def check(p):
    def require(ok,why):
        if not ok: raise ValueError(why)
    fps=Fraction(str(p["fps"]))
    require(fps>0,"fps")
    def F(second):
        return int(Fraction(str(second))*fps+Fraction(1,2))
    total=p['frames']
    require(type(total)==int and total>0,"frames")
    require(len(p['segments']) and p['segments'][-1]['b']==total,'片长')
    cap=Fraction(str(p["limit"]))
    refs=p['refs']
    require(isinstance(refs,dict) and all(isinstance(x,str) and x.strip() for x in refs.values()),'参考用途')
    require(cap>0,'单镜上限')
    prev=None
    seq=[]
    for i,g in enumerate(p['segments']):
        a,b=F(45*i),min(total,F(45*(i+1)))
        require(type(g['a'])==type(g['b'])==int,'段边界必须是整数帧')
        require((a,b)==(g['a'],g['b']) and a<b,f'第{i+1}段时长')
        for k in ('arc','goal','start','end','memory','carry'):
            require(g[k].strip(),k)
        require(prev is None or prev==g['start'],f'段{i+1}接缝状态')
        prev=g['end']
        t=a
        state=g['start']
        for j,s in enumerate(g['shots']):
            name=f'段{i+1}镜{j+1}'
            require(type(s['a'])==type(s['b'])==int and t==s['a']<s['b']<=b,name+'时间空隙/重叠/越界')
            require((s['b']-t)/fps<=cap,name+'超过单元限长，请在稳定姿态拆开')
            for k in ('why','camera','motion','sound','out','link','post','in'):
                require(isinstance(s[k],str) and s[k].strip(),name+k)
            require(state==s['in'],name+'首尾状态')
            require(isinstance(s['use'],list),name+'图号应为数组')
            require(all(x in refs for x in s['use']),name+'未绑定图')
            require(len(s['use'])<=p.get('max_refs',999),name+'超参考数')
            require(s['motion'] not in seq,name+'重复动作原文')
            for f in re.findall(r'F(\d+)',s['post']):
                require(t<=int(f)<s['b'],name+'后期帧越界 '+f)
            for l,r in re.findall(r'F(\d+)\s*[–—~-]\s*F?(\d+)',s['post']):
                require(t<=int(l)<=int(r)<s['b'],name+'冲击区间越界')
            for line in (s['motion'],s['sound']):
                for m in re.finditer(r'(?<![0-9.])-?\d+\.\d+(?![0-9.%％])',line):
                    stamp=Fraction(m[0])
                    if re.search(r'(?:本镜第|最后|持续|用时|时长|共|保持)\s*$',line[:m.start()]):
                        require(0<=stamp*fps<=s['b']-t,name+'局部时间越界')
                    else:
                        require(t<=F(stamp)<=s['b'] and stamp>=0,name+'正文全片秒越界 '+str(m[0]))
            seq.append(s['motion'])
            state=s['out']
            t=s['b']
        require(t==b and state==g['end'],f'段{i+1}缺尾/终态错误')
    cues=p['cues']
    require(p['source']==[[x[k] for k in ['a','b','speaker','text']] for x in cues],"原文/角色/时间或数量变化")
    channels={}
    for x in cues:
        a,b,who,stamps=x['a'],x['b'],x['speaker'],x['beats']
        require(0<=channels.get(who,0)<=a<b<=total and who.strip() and x['text'].strip(),"台词越界/同轨重叠")
        for field in ('voice','sync','idea','tactic'):
            require(x[field].strip(),'缺少台词字段 '+field)
        channels[who]=b
        if stamps:
            require(len(stamps)==len(re.sub(r'[^\w]','',x['text'])) and a==stamps[0] and stamps==sorted(set(stamps)) and stamps[-1]<b,'字拍 '+x['text'])
        require(all(type(f)==int for f in [a,b]+stamps),'非整帧字拍')
    for k in ('style','draw','jobs','lock','sound','avoid','title','plan'):
        require(p[k].strip(),k)
    return f"OK {len(p['segments'])}段 {len(seq)}镜 {len(cues)}句 {total}帧 @ {fps} fps"
def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
if __name__=='__main__':
    try:
        print(check(read(sys.argv[1])))
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,ZeroDivisionError) as ex:
        sys.exit('FAIL '+str(ex))
