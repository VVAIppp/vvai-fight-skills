"""检查一份可直接投喂的整段提示词。只读文本，不联网。

python -B scripts/lint_prompt.py 提示词.txt --cast 李白,杜甫 --lines 诗句.txt --seconds 45 --tail-sheet --ban 水墨,月夜

错误（必须改）会让退出码为 1，提醒（自己判断）不影响退出码。
脚本只能查写法，好不好看要看成片。
"""
import argparse
import re
import sys
from pathlib import Path

SHOT = re.compile(r'【\s*([\d.]+)\s*[—–\-~至]+\s*([\d.]+)\s*秒?\s*】(.*?)(?=\n\s*【|\Z)', re.S)
SHOT_OLD = re.compile(r'^\s*([\d.]+)\s*[—–\-]+\s*([\d.]+)\s*秒\s*[｜|](.*?)(?=^\s*[\d.]+\s*[—–\-]+\s*[\d.]+\s*秒\s*[｜|]|^\s*【|\Z)', re.S | re.M)
SHOT_START = re.compile(r'【\s*[\d.]+\s*[—–\-~至]+|^\s*[\d.]+\s*[—–\-]+\s*[\d.]+\s*秒\s*[｜|]', re.M)
SPEECH = re.compile(r'[“「]([^”」]+)[”」]')
MICRO = re.compile(r'半寸|一寸(?!寸)|(?:离|隔|差|剩|错开|让出)[^，。]{0,6}[一两]指|两指(?:宽|高)|半掌|一掌宽|半指|[一二三四五六七八九十]+分之[一二三四五六七八九十]+|三分线|毫米|厘米')
# 只看每镜开头：镜头先对着什么，成片就拍什么。后文提到人名不算。
PROP = re.compile(r'左手|右手|手背|拳|指|腕|肘|杯|碗|灯|绳|缆|索|榫|闩|槛|板缝|板看|湿板|甲板|船舷|木舷|左舷|右舷|贴舷|舷边|木纹|刀尖|刀柄|刀镡|刃|鞘|笔尖|笔锋|笔毫|毫|靴|窗格|框|沿水|贴水|贴槛|长钩|钩尖|钩头|竹杖|枪尖|剑尖|旗杆|琴弦|箫|扇面|窗板|窗缝|竹帘|帘绳|金钗|步摇')
PERSON = re.compile(r'脸|双人|两人|中景|正面|全身|半身|背影|背后|肩后|身后|身侧|主观|人物|远景|全景|鸟瞰|俯冲')
OPEN = 26
WIDE = re.compile(r'远景|全景|鸟瞰')
TIGHT = re.compile(r'特写|近景')
BODY = re.compile(r'脸|眼|回过头|大步|全身|正面|近景|半身|冲|跃|跳|扑|挥|抡|劈|翻身|狂奔|俯冲|站在|转身|举')
COVER = re.compile(r'满幅|盖住|盖满|全黑|漆黑|遮满|占满|铺满')
# 画风：总述和镜头要说同一件事，见 references/style.md。
STYLE = re.compile(r'【画风】(.*?)(?=\n\s*【|\Z)', re.S)
EMPTY = re.compile(r'唯美|绝美|梦幻|史诗|震撼|高级感|氛围感|电影感|大师级|大气磅礴|国风|意境|东方美学|视觉盛宴')
CHEAP = re.compile(r'金光闪闪|金粉|流光|粒子')
BLANK = re.compile(r'<[^<>\n]*[\u4e00-\u9fff][^<>\n]*>')
OWN = re.compile(r'招式全是([^，。]{2,16}?)的颜料')
GENRE = re.compile(r'水墨|国画|工笔|油画|版画|赛璐璐|浮世绘')
FLAT = re.compile(r'手绘动画|动画电影|热血动画|动漫|漫画|二次元|二维|赛璐璐|勾边|描边|勾线')
RUSH = re.compile(r'扎向镜头|冲向镜头|直刺镜头|刺向镜头|直冲镜头')
GROW = re.compile(r'从半身|涨到|越来越大|越冲越大|转眼涨|由小变大')
FLESH = re.compile(r'骨相|皮肤|织纹|经纬|胡须分|一根根')
PAINT = re.compile(r'颜料|彩墨|流彩|刷痕|飞白|干笔')
GOLD = re.compile(r'金箔')
INK = re.compile(r'浓墨|墨迹|泼墨|一笔')
STAR = re.compile(r'星点|星屑|冷白的小点')
DARK = re.compile(r'漆黑|全黑|乌黑|黑色|墨黑|深色|深褐|暗')
SHEET = re.compile(r'尾帧是[^。]{0,6}(?:人物|设定图)')
WHO = r'{}[：:](.*?)(?=(?:{})[：:]|\Z)'
NEG = re.compile(r'不要|不得|禁止|避免|没有|不再|不能|不可|无需')


def style(text, shots, cast=(), flat=False):
    """总述写了材质，大招镜头里也要写到，否则切到第二镜就没了。"""
    errors, warns = [], []
    head = text[:SHOT_START.search(text).start()]
    block = STYLE.search(head)
    for word in sorted(set(EMPTY.findall(head))):
        errors.append(f'总述里的“{word}”画不出来，换成看得见的颜色、形状和材质')
    if not flat:
        for word in sorted(set(FLAT.findall(head))):
            errors.append(f'总述里的“{word}”会把人带成平涂描线的 2D，压过人物图。照人物图写骨相、皮肤和布料。人物图本来就是 2D 时加 --flat')
        if SHEET.search(head) and not FLESH.search(head):
            warns.append('总述没写人物质感，切镜以后人容易变成 2D。照人物图写皮肤、胡须、布料看得见什么')
    for word in sorted(set(GENRE.findall(head))):
        warns.append(f'总述里的“{word}”是画种名，换成首帧里看得见的颜料、刷痕和颜色，否则容易把颜色带偏')
    for blank in sorted(set(BLANK.findall(text))):
        errors.append(f'模板里的{blank}没有填')
    for i, (_, _, body) in enumerate(shots, 1):
        for word in sorted(set(EMPTY.findall(body)) | set(CHEAP.findall(body))):
            warns.append(f'镜{i} 的“{word}”画不出来，或者会出廉价特效，换成看得见的东西')
        for word in sorted(set(re.findall(r'(?:水墨|国画|工笔|油画)[风画]?', SPEECH.sub('', body)))):
            warns.append(f'镜{i} 的“{word}”是画种名，换成看得见的颜料和刷痕')
    for where, part in [('总述', head)] + [(f'镜{i}', b) for i, (_, _, b) in enumerate(shots, 1)]:
        if '金箔只在' in part:
            errors.append(f'{where}写了“金箔只在……”，实测出来是一整块金箔铺满画面。写它贴在什么上、一片有多大')
    people = head.split('【人物】')[-1]
    owned = {}
    for name in cast:
        part = re.search(WHO.format(re.escape(name), '|'.join(map(re.escape, cast))), people, re.S)
        colours = OWN.search(part.group(1)) if part else None
        if colours:
            owned[name] = set(re.split(r'[和、]', colours.group(1)))
    if len(cast) == 2 and PAINT.search(head):
        if len(owned) < 2:
            warns.append('【人物】段没写清两个人的颜料，照“招式全是X和Y的颜料”写，脚本才能查归属')
        elif owned[cast[0]] & owned[cast[1]]:
            both = '、'.join(sorted(owned[cast[0]] & owned[cast[1]]))
            errors.append(f'两个人的颜料都有“{both}”，分不清是谁的招，换掉一方的')
        else:
            for i, (_, _, body) in enumerate(shots, 1):
                who = [m.group(1) for m in re.finditer(r'(?:^|[。，！？；”])\s*(' + '|'.join(map(re.escape, cast)) + ')', SPEECH.sub('', body))]
                if len(set(who)) != 1:
                    continue
                other = cast[1] if who[0] == cast[0] else cast[0]
                if all(c in body for c in owned[other]) and '颜料' in body and not any(c in body for c in owned[who[0]]):
                    warns.append(f'镜{i} 出招的像是{who[0]}，颜料写的是{other}的，核一下')
    if block and han(block.group(1)) > 260:
        warns.append(f'【画风】段有 {han(block.group(1))} 个字，压到两百字上下，材质写进大招镜头')
    later = [SPEECH.sub('', body) for _, _, body in shots[1:]]
    for name, pattern in (('金箔', GOLD), ('颜料或流彩', PAINT)):
        if later and pattern.search(head) and not any(pattern.search(b) for b in later):
            errors.append(f'总述写了{name}，第一镜以后没有一镜写到，成片里切走就没了。挑几个大招镜写在巨物身上')
    if later and STAR.search(head) and not any(STAR.search(b) for b in later):
        warns.append('总述写了星点，后面一镜都没有。挑一个暗的、空的镜头写上，不要就从总述里删掉')
    painted = [i for i, b in enumerate(later, 2) if PAINT.search(b) or GOLD.search(b) or INK.search(b)]
    need = round(shots[-1][1] / 45 * 6)
    if PAINT.search(head) and 0 < len(painted) < need:
        warns.append(f'带材质的镜头只有 {len(painted)} 个，这个时长写到 {need} 个左右，画风才撑得住')
    gold = [i for i, b in enumerate(later, 2) if GOLD.search(b)]
    near = [(i, i + 1) for i in gold if i + 1 in gold]
    if near:
        warns.append(f'挨着的两镜都写了金箔 {near}，试片里第二镜会偏满，去掉一镜或写成“三四片”')
    if len(shots) > 10 and len(gold) > 0.3 * len(shots):
        warns.append(f'有 {len(gold)} 镜写了金箔，太多就成了满屏金。镜号 {gold}')
    for i, b in enumerate(later, 2):
        if sum(bool(p.search(b)) for p in (PAINT, GOLD, STAR)) == 3:
            warns.append(f'镜{i} 颜料、金箔、星点全写了，只留一样，把字数还给动作')
        if '碎金箔' in b:
            warns.append(f'镜{i} 写了“碎金箔”，实测三次里两次只有火星大的小点。想看见箔就写“皱金箔”和大小')
    return errors, warns


def only(text):
    return re.sub(r'[^\u4e00-\u9fff]', '', text)


def recital(shots, lines):
    """把引号里的字按顺序接起来，长句拆在两镜也认得出。返回整串、每个字在第几镜、后半句所在的镜。"""
    said, where = '', []
    for i, (_, _, body) in enumerate(shots, 1):
        for s in SPEECH.findall(body):
            said += only(s)
            where += [i] * len(only(s))
    tails = set()
    for line in lines:
        at = said.find(only(line)) if only(line) else -1
        if at >= 0:
            tails |= set(where[at:at + len(only(line))]) - {where[at]}
    return said, where, tails


def balance(shots, cast, tails):
    """两个人念诗的次数和空档。说话人取引号前最近一个小句开头的人名，没有再取最近的人名。只提醒。"""
    warns, turns = [], {n: [] for n in cast}
    for i, (a, b, body) in enumerate(shots, 1):
        for m in SPEECH.finditer(body):
            if han(m.group(1)) < 4:
                continue
            before = body[:m.start()]
            heads = [(h.start(1), h.group(1)) for h in re.finditer(r'(?:^|[。，！？；”])\s*(' + '|'.join(map(re.escape, cast)) + ')', before)]
            near = heads or [(before.rfind(n), n) for n in cast]
            who = max(near)[1] if max(near)[0] >= 0 else next((n for n in cast if n in body), None)
            if who:
                turns[who].append((a, b, i in tails))
    total = shots[-1][1]
    count = {n: sum(not t for _, _, t in v) for n, v in turns.items()}
    if len(cast) == 2 and abs(count[cast[0]] - count[cast[1]]) > 1:
        warns.append('念诗次数差太多：' + '，'.join(f'{n} {c} 句' for n, c in count.items()))
    for n, v in turns.items():
        clock = 0.0
        for a, b, _ in v + [(total, total, False)]:
            if a - clock > 15:
                warns.append(f'{n} 从 {clock:.1f} 秒到 {a:.1f} 秒没有念诗，超过 15 秒')
            clock = b
    return warns


def han(text):
    return len(re.findall(r'[\u4e00-\u9fff]', text))


def parse(text):
    hits = SHOT.findall(text) or SHOT_OLD.findall(text)
    return [(float(a), float(b), body.strip()) for a, b, body in hits]


def lint(text, seconds=45.0, cast=(), lines=(), ban=(), tail_sheet=False, part=False, flat=False):
    errors, warns = [], []
    shots = parse(text)
    if not shots:
        return ['找不到【起—止秒】格式的镜头'], [], {}
    clock = 0.0
    for i, (a, b, _) in enumerate(shots, 1):
        if abs(a - clock) > 0.011:
            errors.append(f'镜{i} 从 {a} 秒开始，上一镜停在 {clock} 秒')
        if b <= a:
            errors.append(f'镜{i} 时长不是正数')
        clock = b
    if abs(clock - seconds) > 0.011:
        errors.append(f'总时长 {clock} 秒，应为 {seconds} 秒')

    total = max(clock, 0.01)
    said_all, where, tails = recital(shots, lines)
    clauses = {only(c) for line in lines for c in re.split(r'[，、。！？；,!?;/\s]', line)}
    propless = prop = 0.0
    negatives = 0
    prop_ids = []
    for i, (a, b, body) in enumerate(shots, 1):
        span = b - a
        plain = SPEECH.sub('', body)
        said = SPEECH.findall(body)
        tiny = [s for s in said if han(s) <= 3 and only(s) not in clauses]
        if tiny:
            errors.append(f'镜{i} 逐字触发：{"、".join(tiny[:4])}。整句写成一次台词，动作只写一个')
        for m in sorted(set(MICRO.findall(plain))):
            errors.append(f'镜{i} 有看不出来的小尺寸“{m}”，换成画面里的大小关系')
        if han(plain) > 85:
            warns.append(f'镜{i} 有 {han(plain)} 个字，超过 80 了，大概率塞了两件事，拆开或删')
        if han(body) < 12:
            warns.append(f'镜{i} 只有 {han(body)} 个字，没写清谁在做什么')
        if han(plain) / span > 75:
            warns.append(f'镜{i} 每秒 {han(plain) / span:.0f} 字，画不完')
        if cast and not any(n in body for n in cast):
            propless += span
        opening = plain[:OPEN]
        if (PROP.search(opening) or '特写' in opening) and not PERSON.search(opening) and not any(n in opening for n in cast if len(n) > 1):
            prop += span
            prop_ids.append(i)
        for s in said:
            if han(s) >= 4:
                need = han(s) * 0.21
                if span + 0.01 < need:
                    warns.append(f'镜{i} 只有 {span:.1f} 秒，念不完“{s}”（约 {need:.1f} 秒）')
                if i not in tails and not BODY.search(plain):
                    warns.append(f'镜{i} 念诗时看不到脸或全身动作')
        if RUSH.search(plain) and not GROW.search(plain):
            warns.append(f'镜{i} 冲向镜头，没写大小怎么变，可能一上来就占满，像定住了。写“一秒之内从半身涨到占满画面”')
        negatives += len(NEG.findall(body))
    if prop / total > 0.10:
        note = f'镜头对着手或道具共 {prop:.1f} 秒，占 {prop / total:.0%}。镜号 {prop_ids}'
        if prop / total > 0.20:
            errors.append(note + '，上限 20%')
        else:
            warns.append(note + '，除了兵器相撞这类动作，静物特写压到 10% 以内')
    if cast and propless / total > 0.25:
        errors.append(f'没有出现人物名的镜头共 {propless:.1f} 秒，占 {propless / total:.0%}，上限 25%')
    if negatives > 3:
        warns.append(f'镜头里有 {negatives} 处否定句，改写成要画什么')
    spans = [b - a for a, b, _ in shots]
    if len(spans) > 5 and max(spans) < 2 * min(spans):
        warns.append(f'最长镜 {max(spans):.1f} 秒，最短镜 {min(spans):.1f} 秒，快慢没有拉开')
    scales = ['远' if WIDE.search(b[:OPEN]) else '近' if TIGHT.search(b[:OPEN]) else '' for _, _, b in shots]
    for i in range(len(scales) - 2):
        if scales[i] and scales[i] == scales[i + 1] == scales[i + 2]:
            warns.append(f'镜{i + 1} 到镜{i + 3} 连着三个{scales[i]}景，中间换一个')
    rate = len(shots) / total
    if rate > 0.62:
        warns.append(f'平均每镜 {total / len(shots):.1f} 秒，偏碎')
    if rate < 0.33:
        warns.append(f'平均每镜 {total / len(shots):.1f} 秒，打斗段会显得慢')

    head = text[:text.find(shots[0][2][:12])] if shots[0][2] else text[:400]
    for word in ban:
        if word and word in head:
            errors.append(f'总述里写了首帧没有的画风词“{word}”，会把首帧的颜色冲掉')
    for box, found in zip((errors, warns), style(text, shots, cast, flat)):
        box += found
    tail_sheet = not part and (tail_sheet or bool(SHEET.search(text[:SHOT_START.search(text).start()])))
    if tail_sheet and not (COVER.search(shots[-1][2]) and DARK.search(shots[-1][2])):
        errors.append('尾帧是人物设定图，最后一镜要用深色实物盖满画面，否则设定图会提前露出来')

    cursor = 0
    joined = '\n'.join(body for _, _, body in shots)
    squash = only(joined)
    for line in lines:
        key = only(line)
        if not key:
            continue
        n = max(said_all.count(key), squash.count(key))
        if n != 1:
            errors.append(f'诗句“{line.strip()}”在镜头里出现 {n} 次，应为 1 次')
            continue
        pos = said_all.find(key)
        if pos < 0:
            errors.append(f'诗句“{line.strip()}”没有放进引号，模型不会念')
            continue
        used = sorted(set(where[pos:pos + len(key)]))
        if len(used) > 2 or used[-1] - used[0] > 1:
            warns.append(f'诗句“{line.strip()}”拆在镜{used}，最多拆到相邻两镜')
        if pos < cursor:
            errors.append(f'诗句“{line.strip()}”顺序不对')
        cursor = pos
    stats = dict(shots=len(shots), chars=han(text), prop=round(prop / total, 2), no_cast=round(propless / total, 2),
                 每镜字数=[han(SPEECH.sub('', b)) for _, _, b in shots], 剪影=[i for i, s in enumerate(shots, 1) if '剪影' in s[2]],
                 金箔=[i for i, s in enumerate(shots, 1) if GOLD.search(s[2])], 念字=len(said_all))
    if len(stats['剪影']) > 5:
        warns.append(f'剪影写了 {len(stats["剪影"])} 次，两三次就够')
    if stats['chars'] > 650 + 43.5 * total:
        warns.append(f'全文 {stats["chars"]} 字，偏长。45 秒写一千五到两千三百字就够')
    if total > 20 and len(said_all) > 100 * total / 45:
        warns.append(f'要念 {len(said_all)} 个字，偏满。45 秒念 50 到 90 个字')
    if not re.search(r'【声音】\s*\S', text):
        warns.append('没有【声音】段，念法、环境声和“没有字幕”都没交代')
    elif '字幕' not in text:
        warns.append('没有写“没有字幕和文字”')
    outro = only(text.split('【声音】')[-1]) if '【声音】' in text else ''
    for line in lines:
        if len(only(line)) > 4 and only(line) in outro:
            warns.append(f'【声音】段里又写了一遍“{line.strip()}”，模型可能念两次')
    if len(cast) > 1 and total > 20 and said_all:
        warns += balance(shots, cast, tails)
    return errors, warns, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--seconds', type=float, default=45)
    ap.add_argument('--cast', default='')
    ap.add_argument('--lines')
    ap.add_argument('--ban', default='')
    ap.add_argument('--tail-sheet', action='store_true')
    ap.add_argument('--part', action='store_true', help='只是一段节选，不查片尾')
    ap.add_argument('--flat', action='store_true', help='人物图本来就是平涂描线的 2D')
    a = ap.parse_args()
    split = lambda s: [x for x in re.split(r'[,，]', s) if x]
    lines = Path(a.lines).read_text(encoding='utf-8-sig').splitlines() if a.lines else []
    errors, warns, stats = lint(Path(a.file).read_text(encoding='utf-8-sig'), a.seconds, split(a.cast), lines, split(a.ban), a.tail_sheet, a.part, a.flat)
    print('统计', {k: stats[k] for k in ('shots', 'chars', 'prop', 'no_cast', '念字') if k in stats})
    for k in ('每镜字数', '剪影', '金箔'):
        if k in stats:
            print('统计', k, stats[k])
    for e in errors:
        print('错误', e)
    for w in warns:
        print('提醒', w)
    print('通过' if not errors else f'{len(errors)} 处必须改')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
