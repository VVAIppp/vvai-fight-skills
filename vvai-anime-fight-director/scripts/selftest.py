"""Run with python -B scripts/selftest.py. No network or external packages."""
import copy
from pathlib import Path
from validate import check,read
from render import render
from lint_prompt import lint
from fractions import Fraction

def expect_fail(p,mut):
    z=copy.deepcopy(p)
    mut(z)
    try:check(z)
    except (ValueError,KeyError,TypeError):return
    raise AssertionError('Invalid plan accepted')

GOOD='''首帧是场景图：深靛青的浪，蜜桃色的云。

【画风】江水是流动的颜料，深靛青打底，浪脊上贴着皱金箔。

【人物】甲：招式全是靛青和雪白的颜料，往上掀。乙：招式全是熔金和菊黄的颜料，往下沉。

【0.0—2.4秒】镜头贴着江面往前冲，一口气冲到甲面前。甲站在船头仰天举杯，高声吟：“大江东去浪淘尽”
【2.4—3.6秒】大远景。甲挥刀劈下，一道比山还高的巨浪立起来，靛青和雪白的颜料绞在一起，浪脊掀起门板大的皱金箔。
【3.6—6.0秒】水下仰拍。乙向下沉，黑色船底压过头顶，最后整个画面是漆黑的木板。
'''
def lint_cases():
    kw=dict(seconds=6,cast=['甲','乙'],lines=['大江东去浪淘尽'],ban=['月夜'],tail_sheet=True)
    errors,_,stats=lint(GOOD,**kw)
    assert not errors and stats['shots']==3,errors
    bad={
      '断时间':('【2.4—3.6秒】','【2.6—3.6秒】'),
      '缺尾':('3.6—6.0秒','3.6—5.0秒'),
      '逐字触发':('甲挥刀劈下，','“去”字落下，甲挥刀劈下，'),
      '小尺寸':('比山还高','高出半寸'),
      '首帧外画风':('蜜桃色的云','月夜的云'),
      '漏诗':('大江东去浪淘尽','大江东去'),
      '尾镜没盖满':('最后整个画面是漆黑的木板','阳光照进水里'),
      '道具开头':('大远景。甲挥刀劈下','贴着灯芯和缆绳。火苗跳动')}
    for name,(old,new) in bad.items():
        assert GOOD.count(old)==1,name
        assert lint(GOOD.replace(old,new),**kw)[0],name
    style={
      '空话':('深靛青打底，','唯美梦幻，深靛青打底，'),
      '金箔只写在总述':('，浪脊掀起门板大的皱金箔',''),
      '颜料只写在总述':('靛青和雪白的颜料绞在一起，',''),
      '写成二维':('江水是流动的颜料','手绘动画电影，江水是流动的颜料'),
      '墨线勾边':('浪脊上贴着皱金箔。','浪脊上贴着皱金箔，衣袍用墨线勾边。'),
      '两人同色':('熔金和菊黄','雪白和菊黄'),
      '模板没填':('往下沉。','<怎样运动>。'),
      '金箔只在':('浪脊掀起门板大的皱金箔','金箔只在浪尖迸开')}
    for name,(old,new) in style.items():
        assert GOOD.count(old)==1,name
        assert lint(GOOD.replace(old,new),**kw)[0],name
    assert not lint(GOOD.replace('往下沉。','往下沉，金箔只归乙。'),**kw)[0]
    assert not lint(GOOD.replace('江水是流动的颜料','手绘动画电影，江水是流动的颜料'),**kw,flat=True)[0]
    _,warns,_=lint(GOOD.replace('深靛青打底，','水墨画，深靛青打底，'),**kw)
    assert any('画种名' in w for w in warns),warns
    split=GOOD.replace('大江东去浪淘尽”','大江东去，”').replace('甲挥刀劈下，','甲挥刀劈下，吼：“浪淘尽”')
    errors,warns,_=lint(split,**kw)
    assert errors and all('逐字触发' in e for e in errors),errors
    split=GOOD.replace('大江东去浪淘尽”','大江东去，”').replace('甲挥刀劈下，','巨浪压顶，“浪淘尽千古”')
    errors,warns,_=lint(split,**{**kw,'lines':['大江东去，浪淘尽千古']})
    assert not errors and not any('看不到脸' in w for w in warns),(errors,warns)
    assert lint(GOOD.replace('“大江东去浪淘尽”','大江东去浪淘尽'),**kw)[0]
    assert not any('小尺寸' in e for e in lint(GOOD.replace('比山还高','一寸寸长到比山还高'),**kw)[0])
    assert any('【声音】' in w for w in lint(GOOD,**kw)[1])
    rush=GOOD.replace('甲挥刀劈下，','甲直直扎向镜头，')
    assert any('冲向镜头' in w for w in lint(rush,**kw)[1])
    assert not any('冲向镜头' in w for w in lint(rush.replace('扎向镜头，','扎向镜头，从半身涨到占满画面，'),**kw)[1])
    fixed=GOOD.replace('大江东去浪淘尽','一寸相思一寸灰')
    assert not lint(fixed,**{**kw,'lines':['一寸相思一寸灰']})[0]
    fixed=GOOD.replace('“大江东去浪淘尽”','“山一程，”').replace('甲挥刀劈下，','甲挥刀劈下，“水一程”')
    assert not lint(fixed,**{**kw,'lines':['山一程，水一程']})[0]
    sheet=GOOD.replace('蜜桃色的云。','蜜桃色的云。尾帧是人物设定图。').replace('最后整个画面是漆黑的木板','乙的脸占满亮堂堂的画面').replace('黑色船底压过头顶，','')
    assert any('尾帧是人物设定图' in e for e in lint(sheet,**{**kw,'tail_sheet':False})[0])
    swap=GOOD.replace('靛青和雪白的颜料绞在一起','熔金和菊黄的颜料绞在一起').replace('朝乙砸过去','砸过去')
    assert any('颜料写的是乙的' in w for w in lint(swap,**kw)[1]),lint(swap,**kw)[1]
    assert not any('颜料写的是' in w for w in lint(GOOD,**kw)[1])
    long='【0.0—2.0秒】甲正面全身，高声吟：“大江东去浪淘尽”\n【2.0—40.0秒】甲和乙对砍。\n【40.0—45.0秒】甲转身吼：“千古风流人物”'
    warns=lint(long,45,['甲','乙'])[1]
    assert any('次数差太多' in w for w in warns) and any('乙 从 0.0 秒' in w for w in warns),warns
    sample=(Path(__file__).resolve().parents[1]/'assets/example-45s.txt').read_text(encoding='utf-8-sig')
    errors,warns,stats=lint(sample,45,['李白','杜甫'],tail_sheet=True)
    assert not any('念诗' in w for w in warns),warns
    assert not errors and stats['shots']==25,(errors,stats)
    return len(bad)+len(style)

def scene(n,fps):
    p=read(Path(__file__).resolve().parents[1]/'assets/demo.json')
    template=p['segments'][0]
    p.update(frames=n,fps=fps,limit=45.1,segments=[])
    a=0
    while a<n:
        i=len(p['segments'])
        b=min(n,int(Fraction(str(fps))*45*(i+1)+Fraction(1,2)))
        g=copy.deepcopy(template)
        g.update(a=a,b=b,start=str(i),end=str(i+1),shots=g['shots'][:1])
        g['shots'][0].update(a=a,b=b,out=g['end'],motion=str(i)+' 测试动作',**{'in':g['start']})
        p['segments'].append(g)
        a=b
    return p

if __name__=='__main__':
    p=read(Path(__file__).resolve().parents[1]/'assets/demo.json')
    print(check(p))
    assert '专业分镜执行表' in render(p) and '```text' not in render(p)
    print(check(scene(2806,30)))
    print(check(scene(2700,'30000/1001')))
    z=scene(2700,30)
    z['source']=[[1340,1360,'甲','潮回']]
    z['cues']=[dict(a=1340,b=1360,speaker='甲',text='潮回',beats=[1340,1350],voice='断句',sync='回字折返',idea='潮转',tactic='退')]
    print(check(z))
    assert '甲「潮回」' in render(z)
    cases=[
      lambda p:p.update(frames=2701),
      lambda p:p['segments'][1].update(start='reset'),
      lambda p:p['segments'][1]['shots'][0].update(a=1349),
      lambda p:p['segments'][1]['shots'][0].update(a=1351),
      lambda p:p['segments'][0]['shots'][0].update(post='F1349–1350'),
      lambda p:p['segments'][1]['shots'][0].update(motion='92.4秒'),
      lambda p:p['segments'][0]['shots'][0].update(motion=''),
      lambda p:p['segments'][0]['shots'][0].update(use=['lost']),
      lambda p:p['cues'].clear(),
      lambda p:p['cues'][0].update(text='潮落'),
      lambda p:p['cues'][0].update(speaker='乙'),
      lambda p:p['cues'][0].update(beats=[1340,1340]),
      lambda p:p.update(limit=12)]
    for fn in cases:expect_fail(z,fn)
    print('LINT',lint_cases(),'negative prompts')
    print('PASS',len(cases),'negative cases + cross-segment speech + tail + fractional fps')
