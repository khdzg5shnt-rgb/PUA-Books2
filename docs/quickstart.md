# Books2 2.0 本地用法

[回首页](../README.md) · [直接做题](practice.md) · [可用字段](../system/INPUT_FACTS.md) · [案例怎么选](example-matching.md)

日常发截图给助手即可。自己查案例，下载 `docs/Books2.html` 用浏览器打开。页面只查已经写好的虚构题和笔记，不上传内容，不保留练习进度。下面给希望在本机运行的读者。用 Python 3.10 以上版本，在仓库根目录执行，不需要密钥。

## 试三次

```bash
python scripts/books2.py run --request system/EXAMPLE_TIMELINE.json
python scripts/books2.py run --request system/EXAMPLE_MEDIA.json --explain
python scripts/books2.py run --request system/EXAMPLE_HOLD.json
```

第一条用你提供的日程写成“周六得加班，周日倒是空着。”第二条从已经看过的静音画面取材，附案例和出处。第三条确认自己刚发过，提醒先等。相应输入见[上一问](../system/EXAMPLE_TIMELINE.json)、[静音视频](../system/EXAMPLE_MEDIA.json)、[已发待回](../system/EXAMPLE_HOLD.json)。

```bash
python scripts/books2.py practice D07
python scripts/books2.py practice D07 --reveal
python scripts/books2.py practice D07 --branch 2 --reveal
python scripts/books2.py find 回扣 --case C07 --method M06
python scripts/books2.py run --request system/EXAMPLE_PLAN_UPDATE.json --case changed_time --task meaning
```

不带编号的 `practice` 列出所有练习。`find` 只展开一个命中的笔记段落。[完整检索](knowledge-search.md)仍可查多条。运行 `run` 时可指定 `--task reply|meaning|analysis|review|training`。普通输出给一个结果，`--explain` 再给处理依据，`--json` 给完整工作信息。`output.kind=draft` 才是拟稿。`guide` 和 `clarify` 都是写给使用者看的。

## 你提供什么，程序才能写什么

`run` 默认从标准输入读一个 JSON。只传一个对象的已核事实，勿把私人内容放进公开文件、命令行参数或记录。程序不看截图、不识别视频、不联网或发消息。`facts` 在三种写法中只选一种。

| 你手里有什么 | 用法 |
| --- | --- |
| 已经核清的一句话 | [平面字段](../system/INPUT_FACTS.md#字段表)，含发件人和本句作用 |
| 前后交叠、顺序不确定的截图 | [screens](../system/INPUT_FACTS.md#多张图的临时输入)，同一气泡沿用编号 |
| 已排好先后的实际消息 | [events](../system/INPUT_FACTS.md#按已知顺序处理多轮)，自动保留前面约定和仍有效的限制 |

`focus` 是检索短语。`context.previous_question` 可说明笼统的“你呢”承接时间、工作还是偏好，`context.media` 表示实际可见范围。`candidate` 只检查一条用户拟稿，输出不回显正文。`revision.used_variants` 只接受同一示范已用表达的公开编号，例如 `["E032.reply"]`。没有合适的新说法就不再给示范。

只有 `run` 接受可选的 `material`。它和 `candidate` 分开使用。`verified: true` 表示你已核实素材。每段 1 至 60 个可打印字符，结尾不用逗号。成稿会显示这些片段，请自行控制输出去向。多对象必须让 `material.case_key` 和 `context.case_key` 各自匹配选择。截图与顺序事件还要给素材加上 `turn_anchor`，同时核最后已发与待答编号，防止拿旧稿接新消息。

| 已经由事实选定的场景 | 可用的素材 | 合成规则 |
| --- | --- | --- |
| R18 认真提问，R16 求助 | `answer`，可加 `detail` | 先答问题。R18 要求改短时省略附加细节 |
| R25 作品开场，R26 欣赏 | `observation` 和 `reaction` | 需要已核画面。静态或静音时检查明显超出范围的词 |
| R27 新分享 | `reaction`，可加 `observation` | 先观察，后感受 |
| R15、R17、R19、R29 | `reaction` | 留下你对具体事情的反应 |
| R04N 必须通知的新事务 | `update` | 只说变化 |
| R07 补救，R12 更正 | 前者用 `impact` 和 `remedy`，后者用 `correction` | 只处理具体影响或正确信息 |
| R08 对方改期 | `time` | 仅在已核能赴约时拼成确认句 |
| R20 当前可以提议 | `time` 和 `activity` | 例如“周六中午”和“去吃面”，只提议一次 |
| R02、R03、R05、R10、R11、R10W | 只保留已核标记及必要绑定 | 需要时可取一句简短确认，也可到此为止 |

未提供素材、语气高度依赖原句、同轮还有其他待答问题时，程序保留接法给人判断。写作辅助只组合已经提供的文字，不能理解任意自然语言、替你核实空闲或自动改出新梗。检查通过后仍需核原话、事实、语气和边界。`coach.py` 保留旧版 JSON 接口，不接收 `material`。

## 修改资料后

```bash
python scripts/method_cards.py --write
python scripts/reply_examples.py --write
python scripts/build_workbench.py --write
python scripts/books2.py check --full
node --check ui/app.js
python tests/ui_smoke.py
```

前三条从同一套配置重建方法卡、全部出处、短示范页、练习页、情形表与离线页。`check` 会查页面是否过期，`--full` 也跑 Python 全套回归。后两条需 Node，验证打包后的交互，不测手机上的字体和触摸。改 UI 还需在实际浏览器核对窄屏、键盘操作和展开区域。

旧版入口仍保留。`route.py` 只决策，`coach.py` 提供工作提纲，`search_knowledge.py` 负责检索。`books2.py` 共用这些判断，默认不输出整段理论。原始书籍、外部归档、笔记与阅读状态分开维护。
