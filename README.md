# vvai 打斗 skill 两件套

两个 skill 前后接着用：先写一场超燃的人物对决剧本，再把剧本做成视频提示词和成片。Claude Code 和 Codex 都能装。

| skill | 做什么 | 交出什么 |
|---|---|---|
| [vvai-fengshen](vvai-fengshen/SKILL.md)（封神） | 给两个历史人物，查史料、排招、写对决剧本，默认 90 秒，上下两篇各 45 秒 | `剧本.md`、`人物与史料.md` |
| [vvai-anime-fight-director](vvai-anime-fight-director/SKILL.md)（热血动画导演） | 读剧本、人物图、场景图，拆画风，写每段 45 秒的视频提示词，出片后对着成片改 | 出图提示词、视频提示词 |

两个可以单独装，不过“封神”只写到剧本，出片要靠第二个。

## 安装

把两个文件夹整个放进 skill 目录，然后新开一个会话。文件夹名字不要改。

| | Windows | Mac / Linux |
|---|---|---|
| Claude Code | `C:\Users\你的用户名\.claude\skills\` | `~/.claude/skills/` |
| Codex | `C:\Users\你的用户名\.codex\skills\` | `~/.codex/skills/` |

放好以后应该是 `.claude/skills/vvai-fengshen/SKILL.md` 这样，中间不要多套一层文件夹。

检查脚本需要 Python 3，不用另外装东西；只有取色脚本 `palette.py` 要先 `pip install pillow`。

## 使用

写剧本：

```
/vvai-fengshen 墨子打亚历山大
/vvai-fengshen 给项羽找个对手
/vvai-fengshen 随机抽两个人，你定，直接写
```

它会先给三个方向让你选。说“你定，直接写”就一路写完。

出片：

```
/vvai-anime-fight-director 把这个剧本做成片
```

它会写出图提示词和上下两篇视频提示词。准备两张图：场景图，和两个人的人物图。人物图手里只拿打架的那件兵器。生成视频要用你自己的平台和积分，它会先报价，你同意了才跑。

## 自测

```
python vvai-fengshen/scripts/selftest.py
python vvai-anime-fight-director/scripts/selftest.py
```

Windows 上中文显示成乱码的话，先运行 `set PYTHONUTF8=1`（PowerShell 是 `$env:PYTHONUTF8=1`）。

## 说明

- 史料在剧本里都标了出处和可信度，对决和招式是虚构的。
- `vvai-fengshen/assets/人物库.csv` 只是索引，用之前要重新核对史料。
- 里面的模型数字来自 2026 年 12 月用可灵 4.5 实际跑出来的片子，换模型要重新试。
