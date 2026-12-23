"""自测：示例剧本要通过，故意改坏的每一份都要被查出来。抽签要能重现。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
import check,draw
ROOT=Path(__file__).resolve().parent.parent
good=(ROOT/'assets/示例剧本.md').read_text(encoding='utf-8')
# 桅杆上那段近身的正文
FIGHT=good.split('### 00:30–00:37',1)[1].split('〔近身〕\n\n',1)[1].split('\n\n### ',1)[0]
BAD=[('时间断开','### 00:08–00:11','### 00:09–00:11','时间没接上','e'),
 ('切不开上下篇','00:37–00:45','00:37–00:46','正好在 00:45','e'),
 ('结尾不在六种里','**结尾**：看懂','**结尾**：大团圆','不在六种里','e'),
 ('少了一个人的露底','| 露底 | 01:17 | 司马迁 |','| 硬碰 | 01:17 | 司马迁 |','司马迁 没有露底','e'),
 ('开场没交手','**项羽 司马迁**　〔近身〕','**项羽 司马迁**　〔余波〕','没有交手','e'),
 ('近身不够','### 00:30–00:37　在倒下的桅杆上\n\n**项羽 司马迁**　〔近身〕','### 00:30–00:37　在倒下的桅杆上\n\n**项羽 司马迁**　〔余波〕','近身只有 8 秒','e'),
 ('余波太长','**司马迁**　〔四面楚歌〕“夜闻汉军四面皆楚歌！”','**司马迁**　〔余波〕“夜闻汉军四面皆楚歌！”','余波有 10 秒','e'),
 ('近身写虚了',FIGHT,'两人激烈交战，难解难分。','近身写虚了','w'),
 ('近身用虚词',FIGHT,'两人激烈交战，难解难分。','“激烈”太虚','w'),
 ('近身只写一个人',FIGHT,'他劈，他砍，他扫，他撞，他踹，他踢，他顶，他架，他挡，他格，他拽，他抡。','近身里没写司马迁','w'),
 ('兵器写弯','剑身绷直，嗡嗡发颤','剑身压弯','兵器写弯了','w'),
 ('会被拦的词','留下一道墨印','流下一道血','可能被审核拦','w'),
 ('一招拖太长','### 00:45–00:54','### 00:45–00:57','拖长了','w'),
 ('道具提前冒出来','项羽转身，单手抡起','项羽抓住巨箭，单手抡起','“巨箭”表上写','e'),
 ('道具没进正文','| 铜釜 | 00:00 |','| 石马 | 00:00 |','“石马”，正文里找不到','e'),
 ('进场表有空格','| 铜釜 | 00:00 | 00:08 |','| 铜釜 | 00:00 | |','进场表有空格','e'),
 ('招没写出处','| 火牛阵 | 司马迁 |','| 牛车 | 司马迁 |','“火牛阵”没写出处','e'),
 ('近身台词没写谁说的','〔近身〕司马迁：“亦何','〔近身〕“亦何','没写是谁说的','e'),
 ('近身台词没出处','**项羽 司马迁**　〔近身〕','**项羽 司马迁**　〔近身〕项羽：“看剑，休走！”','没写出处','e'),
 ('用了讹传','“力能扛鼎”。甩铜釜、抡船是从这句放大的 | 正史 |','“力能扛鼎” | 讹传 |','是讹传','e'),
 ('念白超字数','“书足以记名姓而已！”\n\n项羽','“'+'书足以记名姓而已'*10+'！”\n\n项羽','超过 90','e'),
 ('有比喻','轰隆隆冲过去','好像打雷冲过去','有比喻','w'),
 ('用了旧诗','“书足以记名姓而已！”\n\n项羽','“飞流直下三千尺！”\n\n项羽','以前用过','w'),
 ('全片字太多','仰头大笑。','仰头大笑。'+'他又站起来往前走'*60,'装不下','w'),
 ('动作塞太多','仰头大笑。','仰头大笑。'+'他又站起来往前走'*12,'动作可能塞多了','w')]
def main():
    bad=0;e,w,info=check.check(good)
    if e:print('示例剧本没通过：',e);bad+=1
    for name,a,b,want,kind in BAD:
        if good.count(a)<1:print('自测用例过期：',name);bad+=1;continue
        e,w,_=check.check(good.replace(a,b,1));got=e if kind=='e' else w
        if not any(want in x for x in got):print('没查出来：',name,got);bad+=1
    if check.check('随便一段话')[0]==[]:print('空稿子没报错');bad+=1
    rows=draw.people();used=draw.used_pairs()
    if any(len(r['tags'])<3 for r in rows):print('人物库有人不到三样东西');bad+=1
    if len({r['名字'] for r in rows})!=len(rows):print('人物库有重名');bad+=1
    names=lambda s,**k:[(a['名字'],b['名字']) for a,b,_ in draw.draw(rows,used,s,**k)]
    if names(5)!=names(5):print('同一个编号抽出来不一样');bad+=1
    for s in range(200):
        for a,b in names(s):
            if frozenset((a,b)) in used:print('抽到写过的组合',a,b);bad+=1
        if any('项羽' not in p for p in names(s,keep='项羽')):print('没留住项羽');bad+=1
        if any({a['身份'],b['身份']}!={'武将','文人'} for a,b,_ in draw.draw(rows,used,s,kinds=['武将','文人'])):print('身份没生效');bad+=1
        x=[(a['文明'],b['文明']) for a,b,_ in draw.draw(rows,used,s,cross=True)]
        if any(a==b for a,b in x):print('跨文明没生效');bad+=1
    print('自测通过' if not bad else '%d 处不对'%bad);sys.exit(bool(bad))
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
