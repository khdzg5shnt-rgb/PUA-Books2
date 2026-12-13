# 路由事实字段

这些字段由当前助手核对截图后使用，不是发给用户的问卷。未知的布尔值保持false，未知的分类用默认值；false不等于已证明相反。不要根据检索词、字数、回复速度或方法名自动填值。

## 当前轮与历史分开

`text_legible=false`仍表示原句未读清，不为绕过核对改成true。只在reply已核待回且无必要新事务、或已核空对话的首次开场时，正文不是该动作的必需输入。解释、分析、复盘、训练、新回复与独立必要通知仍核其需要的原句。对象或方向未知不适用。

`repair_needed`和更正不替代当前求助：R16先答所求，`current_limits`保留已确认的责任与使用更正事实的要求；不据求助新增过错。

收到新回复后，重核latest_sender、pending_reply、function、closed_answer_complete与当前低投入标记。明确已核`latest_sender=other`会清除旧pending；明确为user则设为已发待回，unknown不猜方向。unknown或省略且无已核待回时，入口先给方向核对；默认pending_reply=false不能授权新草稿。已核尚无任何已发消息的首次开场可用none，不需要虚构一条对方消息。没有等待时necessary_new_logistics不再作为补发例外。邀请字段只表示仍有效的回应或待落实安排，不作永久对象标签；已给过的活动拒绝保留其范围，不能因出现新话题又重新追约。既有明确联系、身体和关系边界不能用新表情或普通回复自动解除。

consecutive_low_rounds只统计可见连续轮次。认真提问、求助、明确安排、具体新分享和完整回答不因文字少而算低投入；路由会清除与这些事实冲突的低投入计数，并在fact_adjustments中列出字段。其他矛盾不靠猜测自动消解，需回看原句。

`function=banter`且`reciprocity=mutual`应有当前确实双向接梗的依据，不能只用“哈哈”或表情填写；已核成立时，旧连续低投入计数不覆盖本轮。事实原输入与其他对象不被改写。

## 字段表

| 字段 | 默认值 | 核对含义 |
| --- | --- | --- |
| `speaker_verified` | `false` | 已核对当前对象及每侧发言人；未知不能填true |
| `text_legible` | `false` | 已核准会改变本轮回复的正文、语音内容或转写及引用；未知不能填true |
| `latest_sender` | `"unknown"` | 最近已发方向：user、other或unknown；none仅表示已核尚无已发消息的首次开场；排除系统提示、引用与输入框草稿 |
| `turn_gap` | `"none"` | 已发消息的时序、方向、缺失内容或本轮待答内容仍待核；优先由助手读已有上下文解决。 |
| `pending_reply` | `false` | 当前最后一条是用户已发且对方未回；已有新回复时重置false |
| `necessary_new_logistics` | `false` | 未回期间确有独立必要的新事务，不能借机催问 |
| `refusal_scope` | `"none"` | 当前明确拒绝的具体范围；不由语气、单字或旧标签推断 |
| `boundary_expressed` | `false` | 当前已确认具体话题/称呼等边界，不等于拒绝全部联系 |
| `current_scope_relation` | `"unknown"` | 已核当前内容与已有被拒方向的关系：同一、不同或尚不清楚；不同不表示边界撤回 |
| `repair_needed` | `false` | 有证据确认具体行为及影响需要修复；不默认归责用户 |
| `invitation` | `"none"` | 本轮仍有效的邀约回应或待落实安排；不是对象永久状态 |
| `function` | `"unknown"` | 最新一轮最需要回应的作用；认真提问/求助优先于旧短答标签 |
| `closed_answer_complete` | `false` | 她的简短回答已完成一个封闭问题；新认真内容不被该标记盖过 |
| `consecutive_low_rounds` | `0` | 截至当前可见窗口连续低投入轮数；历史缺口不能当作从无主动 |
| `current_turn_low` | `false` | 本轮是否仍无展开、无反问且无新信息；不能只按字数判断 |
| `reciprocity` | `"unknown"` | 可见行为中的双向或持续单边状态，不是人格或兴趣概率 |
| `goal` | `"reply"` | 本轮动作目标，由用户提出或助手按已核事实选择；不覆盖明确拒绝、认真提问或现实安排 |
| `invite_ready` | `false` | 已核有适合提出邀请的事实基础；未知不自动满足 |
| `user_availability_known` | `false` | 用户真实空闲已核实，不编日期 |
| `activity_verified` | `false` | 拟提活动和安排真实已核实，不编顺路或假活动 |
| `shared_callback_available` | `false` | 当前内容确有自然关联的共同经历或旧话题；不是历史上有过素材就填true |
| `roleplay_shared` | `false` | 双方正在自愿接同一个角色玩笑，不等于现实身份或其他许可 |
| `advice_requested` | `false` | 她明确求办法；不是看见情绪就假定要被指导 |
| `urgent_practical_need` | `false` | 有已核的紧要现实事务，不是制造紧迫感 |

## 分类可选值

| 字段 | 可选值 |
| --- | --- |
| `latest_sender` | `unknown`, `user`, `other`, `none` |
| `turn_gap` | `none`, `order`, `sender`, `missing`, `content` |
| `current_scope_relation` | `unknown`, `same`, `different` |
| `refusal_scope` | `none`, `contact`, `physical`, `romance`, `activity`, `channel` |
| `invitation` | `none`, `accepted`, `alternative`, `cancelled_with_repair`, `no_alternative`, `cancelled_without_repair`, `open_to_activity`, `settled`, `will_update` |
| `function` | `unknown`, `insult`, `logistics`, `correction`, `distress`, `advice_request`, `good_news`, `question`, `post_date`, `banter`, `opening`, `sharing`, `appreciation`, `closing` |
| `reciprocity` | `unknown`, `mutual`, `consistently_one_sided` |
| `goal` | `reply`, `invite`, `appreciate` |

`function=sharing`必须是拒绝之外确实新增的内容；拒绝理由本身不算另一项新分享。只有拒绝本身时按拒绝处理；同轮还有问题或求助时用当前最需要回应的作用。具体边界仍由refusal_scope或boundary_expressed保留，不由正常回复自动清空。

`function=appreciation`表示她确实赞美或表达好意；`goal=appreciate`表示用户想表达欣赏，方向不同。普通礼貌可自然承接，不等于关系意愿。

`current_scope_relation=different`只在确有另一项允许范围的内容或安排时填。换日期再约被拒活动、拒绝理由或笑着说不都不算不同。若同一个活动后来由对方本人明确重新答应，先据原话更新当前事实，不让仍有效的拒绝与新同意同时冒充事实。关系不明且会影响落实安排时，R00S只向用户核一项；有可用上下文就先自行核准。详见[范围说明](CONTENT_SCOPE.md)。

## 请求格式

### 按已知顺序处理多轮

时间顺序已经核准时，`facts.events` 从最早到最近写 1 至 500 条已发消息。编号是不重复的正整数，先后看列表位置。示例见 [EXAMPLE_TIMELINE](EXAMPLE_TIMELINE.json)。顺序或发件人不确定时改用下方 `screens`。两种输入互斥。保留 `speaker_verified`、`text_legible`；末端被裁掉用 `turn_gap`，不能自己猜结果。

- 自己已发只记 `id` 和 `sender=user`。对方已发用 `sender=other`，直接附本条的 `function`、`advice_requested`、`current_scope_relation` 等字段。不要在最外层重复填写这些字段、最后方向、待回与限制。
- `invitation` 只写已核实的安排变化。旧安排跨轮保留，后来取消覆盖旧确认。新的日常闲聊不自动重提旧约。一次只处理同一个安排。
- `limit` 可选 `contact / physical / romance / channel / activity / topic`。不同项分别保留。只有对方明确改变同一范围时才填 `reopen`，不能填 `contact`。一句普通新话不能解除先前的明确拒绝。同类多条限制不能单独区分时，保留限制并人工核对。
- `resolves` 只能指向同一轮较早的待答请求。自己发过以后重开一轮。`reply_to_id` 在外层指定本轮主要回应内容，具体用法同截图。
- 返回的 `timeline` 只记条数、有效限制、安排和未处理请求编号。本轮存在缺口时不把待答编号当成定论。没有会话数据库。

### 作品和前一问

请求层 `context.media` 可选 `unknown / unavailable / cover / photo / muted / video`。`context.previous_question` 可选 `unknown / availability / preference / work / location`。多对象输入请带同一个 `case_key`。见[匹配说明](../docs/example-matching.md)。仅新入口 `books2.py run` 接受[已核实的写作片段](../docs/quickstart.md)，旧入口不接收私人聊天原文。

### 多张图的临时输入

在当前对象的 `facts` 中可附 `screens`。每个子列表按单张图里可见的先后排列。已发气泡使用正整数 `id` 和已核的 `sender`。编号大小没有时间含义。只给同一条已核气泡复用编号。草稿、旧引文、系统行可省略，也可仅记 `kind` 为 `draft`、`quote` 或 `notice`。不放原话、图片、昵称或账号。见[可运行的重叠截图示例](EXAMPLE_REQUEST.json)。

当前对象、仍有效的边界和原有安排状态放在外层；本轮确有安排更新时可按下文标在对应气泡。使用多图时，`function`、`closed_answer_complete`、`current_turn_low`、`advice_requested`、`urgent_practical_need`、`roleplay_shared`、`current_scope_relation`、`shared_callback_available` 写在所属已发气泡的 `facts` 中，可按需省略。两张图里同一条气泡的补充标记可以合并；不同气泡的内容观察不拼接，标注冲突时先回图复核。

`shared_callback_available`现在与角色玩笑一样按当前气泡核对；旧的多图请求若把它放在外层，应先根据已有原句移到真正相关的气泡，不能自动移到最后一条。当前气泡未标记时按默认false处理；另一条或历史轮次的共同话题不会覆盖当前新分享。平面请求仍可直接填该字段，但也必须核当前关联。

语音、编辑与平台撤回按[截图输入规则](SCREENSHOT_PROTOCOL.md#语音编辑与平台撤回)处理。语音条长度不提供正文；同编号的新旧版本相互冲突时先核版本，不合并成事实。已核撤回的正文不作当前待答气泡，平台提示不用于自动解决请求、清除安排或解除拒绝。

外层可给`reply_to_id`，表示助手核过原句后选定的本轮主内容。它与`last_id`不同：`last_id`只决定最新发送方向，`reply_to_id`只能选末个连续对方轮次里可证的已发气泡，不能选用户发言、未知发言人或已被用户回复隔开的旧轮。`screen_window.current_turn_ids`列出本轮可选编号。没有多图标注时不提供这个字段。

默认考虑末条，但同轮仍待答的明确求助优先于后来的普通问题；唯一的紧要实际求助又优先于一般求助。多个同等求助且末条不是其中一项，或前面请求之后只是补充、纠正、收尾而是否仍待答未核时，给`turn_gap=content`，由助手先看原句选主内容。`reply_to_id`不能跳过仍待答的更优先求助；若已解决，按下节明确记录，不靠选择后句暗中抹掉。确实看不到关键原句且影响判断，才向用户补一项。编号只是当前窗口标记，不是消息内容或永久对象档案。

同轮已标`distress`、`good_news`或`correction`，而末条仅为`unknown`、`banter`、`opening`或`closing`时，未选主内容的多图请求也会给`turn_gap=content`。这要求助手回看现有原句，不自动判为求助、强制安慰或重新开启已结束的话题。确认后可选前句，也可在确实收尾或转题时选后句；不需要为非请求伪造`resolves`。若该实质内容与用户已发回复的先后尚不确定，先给`order`而不假定属于本轮；已证在旧轮的内容不阻挡新回复。平面输入和单条消息按原规则处理。

无重叠但有明确日期、时间或用户已说明的先后关系，可在同一 `facts` 中给 `screen_links`，例如 `[[8, 3]]` 表示编号8的已发消息早于编号3。只比较上传顺序不能填写这条关系。同一批图可能有多个可行排序，只要末条唯一就能采用。单图或上下文已清楚时直接走原有平面字段即可；直接填字段而末句不清时用 `turn_gap` 标明缺口。

`settled` 表示活动以及此次所需的时间、集合方式已经过双方确认。`accepted` 仍可能缺一项实际信息。`will_update` 需要对方明确承担下一次确认，例如“我查好告诉你”。“改天吧”本身没有这个承诺。`closing` 只标已经相互收尾的末句，单个“好”、笑声或回复短不足以单独采用。她附了一个新问题或提出地点变更时按该项内容处理。见[虚构对照](CURRENT_TURN.md#安排聊到哪一步)。

### 同轮的安排更新

`invitation`原有外层写法继续可用，表示仍有效的安排状态。多图中若某条对方已发消息确实取消、改期、给替代时间或确认安排，可在该气泡的`facts`里标一个`invitation`；这是核过原话后的显式更新，不是按关键词推断。普通问题、表情和分享不填，气泡中不接受`none`来清空旧拒约。

这一更新与`reply_to_id`分开：主内容可以是前一个问题，后面的取消仍更新本轮安排。只有本轮可确认的对方更新能覆盖外层旧状态；已被用户回复隔开的旧轮不能覆盖。多条更新按截图中的可证先后取最后有效状态，不按上传次序或编号大小决定。不同状态的先后尚不清楚，或更新是否属于本轮尚不清楚时，先核该项；不能借选择主问题跳过它。

| 当前已核的变化 | 标注和处理 |
| --- | --- |
| 先前已定，她本轮明确取消且不给替代 | 更新为`cancelled_without_repair`；其他普通问题仍能答，不再确认旧安排。 |
| 仍愿意参加，但提出的新时间尚未双方确认 | 更新为`accepted`或确有替代时间时`alternative`；核真实可行性，不把新旧时间任一方直接当作已确认。 |
| 她明确说会查好再告知 | 更新为`will_update`；回应同轮其他问题时也把安排确认留给她。 |
| 变更后的必要信息已重新经双方确认 | 更新为`settled`；仅收尾时不用再回。 |

当前输入只描述一个已核活动的安排。多项活动不能混成同一个状态；先由助手在当前上下文分清，本入口不生成个人日程或对象档案。状态更新不撤销身体、恋爱、话题、渠道或私人联系的拒绝，同活动的新同意与旧拒绝仍按范围规则核对。

`screen_window.plan_update`仅给状态码和临时气泡编号，`plan_gap`说明是否缺更新先后或轮次关系。它们不含原话。`current_turn_content`逐条列本轮作用、是否标有问题/求助及主内容；`request_marked`不宣称问题一定仍未解决，后文明确撤回时以原话为准。`turn_coverage`提醒助手核其他请求，仍只用一个主方法和一条成品，不合并成虚构发言。

可运行的[虚构安排变更示例](EXAMPLE_PLAN_UPDATE.json)含三个独立情况：问题加取消、改期待确认、同轮多个请求。默认只选第一个；可用`--case changed_time`或`--case several_requests`切换。没有真实内容，不需用户填写。

### 同轮请求的解决与撤回

只有助手从实际原句核实她后来已解决或明确不再需要某个请求，才在那条**后来已发气泡的顶层**标`resolves`，如`{"id":3,"sender":"other","facts":{"function":"closing"},"resolves":[2]}`。编号2必须是同一轮已标为问题或求助的对方气泡，且有证据早于编号3；编号大小、上传顺序和一句“哈哈”都不提供这个证据。`resolves`不是`facts`里的分类，也不保存原话。用户照常发图，由助手核对。

该标记只关闭指定请求，不清掉整轮，也不改身体、恋爱、活动或联系边界；原气泡上的取消或改期仍由`invitation`独立更新。只解决一个请求时，其他问题、求助和后来新问的内容继续核。目标不存在、不是请求、方向不明、跨过一次用户已发回复或先于原请求的标注会被拒绝；先后或所属轮次尚不清楚时，先核这一个缺口，不擅自添加时序。

原`request_marked`保留历史观察；已核关闭的项另带`request_resolved=true`，并从`turn_coverage.additional_request_ids`排除。`screen_window.request_resolutions`给原请求编号与已核解决气泡编号，`request_gap`仅说明先后或轮次缺口。已解决请求不能再由`reply_to_id`选作本轮主内容。截掉更晚末句时，这些局部更新不能冒充完整当前状态。

示例见[请求更新示例](EXAMPLE_REQUEST_UPDATE.json)：默认是求助已解决后自然收尾；`--case help_before_question`保留前面求助为主；`--case solved_then_question`只答新问题；`--case solved_with_cancellation`不因请求解决恢复已取消的活动。均为虚构元数据，不含私人记录。程序不按原话关键词自动判断解决或撤回。

### 单对象与多对象

若明确知道更晚的消息被整段裁掉，可同时填 `turn_gap`。程序会保留这个已知缺口，避免把可见片段的末条误当作整轮末条。

单对象：`{"task":"reply","facts":{"speaker_verified":true,"text_legible":true,"latest_sender":"other","function":"question"}}`。没有核读的内容不能照抄true。

临时多对象：`{"task":"analysis","cases":{"a":{},"b":{}},"case_key":"b"}`。每个facts对象独立、缺口用自身默认值；不能同时提供全局facts。`--case`和`--task`显式参数优先于请求中的选择。

可选candidate是一条待核草稿，结果不回显草稿。不要加入原句、姓名、账号、截图、地址或对象身份字段；需要保留的上下文只在当前对话核对。stdin不会把请求保存到仓库；手动创建私人输入文件也不得提交。

可选`focus`是至多160字符的检索短词组，由助手按当前内容需要使用，不是另一个事实字段。它只在已选主方法的精确绑定段落里缩小到一处；不改变主方法或行动。一份笔记被引用不代表其所有段落自动适用，未对齐标题的旧页码定位只保留追溯。无需检索时省略或给空字符串，不填null；未命中保留首选，结果不回显词组。不要用它放聊天原文或个人信息。

拟稿时，`focus` 还可通过词组或共现线索匹配[示范表](../docs/reply-examples.md)第一列对应的情境。由助手按上下文选词，只用在本路由、本方法、条件相同的几条示范之间。比如“改期”要先核自己的时间，即使写了“能赴约”也不等于时间已经确认。详见[日常流程](RUNBOOK.md#案例怎么进到回复里)。

方法映射中的可选`focus_aliases`只保存通用检索说法和一个精确`reference`（`path`与`heading`）；每组`phrases`为非空、无重复且最多80字符的短词组。仅固定主方法且字面未命中时采用，不能写真实聊天、身份或对象状态。不同目标同时命中时不自动取一个；恢复首选，不推测动机。它不属于请求事实字段，也不能给当前对象建立档案。

维护来源时，`locator`若与唯一现有Markdown标题完全相同，自动作为该段绑定；旧页码式描述可另附非空、无重复的`section_headings`标题列表。首选段落也属于精确绑定。不存在或重复的显式标题会使检查失败，不退化为整本检索。全库检索仍可发现未绑定笔记，但不能据文件级引用直接执行其中任一段。

### 修改同一条未发草稿

可在 `revision.used_variants` 传同一条示范最多三个不同的既有表达编号。只允许实际存在的 `E编号.reply`、`.alternate`、`.literal`，不可传旧稿正文。旧绑定失效就不再套用，合适表达用尽就只留接法。

`revision`是请求层的可选字段，不是聊天事实。只用于`task=reply`且助手已核草稿尚未发送；修改后仍只交付一个版本。

```json
{"draft_state":"unsent","retained":["no_teasing"],"requested":["shorter","plain"]}
```

| 约束代码 | 当前草稿的要求 |
| --- | --- |
| `different` | 用户说“换一个”，保留同一个事实与动作，改从另一处接话。没有第二句可借就自行重写 |
| `shorter` | 再简短一些，保留必要信息 |
| `plain` | 日常说法，去掉文案腔 |
| `no_teasing` | 本条不用调侃或角色玩笑 |
| `no_question` | 本条不追加问题 |

`retained`沿用同一草稿已确认的要求；`requested`是本次新增要求；用户明确取消某项时用`released`列出，不能同时新增和取消同一项。使用`cases`时，revision还必须带与当前所选对象一致的`case_key`，换对象不能沿用。助手负责核对是否确为同一条未发草稿，程序不会保存历史或自动识别这一点。

#### 把修稿要求绑定到消息

有`screens`的修稿请求应附`revision.turn_anchor`，表示**旧草稿形成时**实际核过的最近已发气泡和待答主内容；只含正整数`last_id`与`reply_to_id`，不含原话、姓名或草稿正文。例如：

```json
{"draft_state":"unsent","requested":["no_question"],"turn_anchor":{"last_id":9,"reply_to_id":3}}
```

编号由助手沿用同一临时窗口内已经核准的气泡身份，不能按新图位置重新编号，也不能将新末句编号写回旧绑定来冒充同稿。`last_id`与`reply_to_id`都要匹配当前`screen_window`：即使主问题不变，后来新增了取消、补充或其他已发气泡，也不能直接套旧草稿要求；同一末句下改选另一个待答问题也要重核。

| `anchor_status` | 含义与处理 |
| --- | --- |
| `matched` | 两项编号都匹配；当前仍可拟回复时应用本条表达要求。 |
| `changed` | 最新已发消息或待答主内容已改变；旧草稿要求不应用到新内容。 |
| `missing` | 已有多图窗口却缺旧稿绑定；先从现有上下文核，不自动索要截图或让用户填写编号。 |
| `unavailable` | 当前编号、时序或待答内容不足以核绑定；不声称已匹配，不绕过原核对与等待。 |
| `manual` | 平面输入无绑定，仍由助手人工确认同一对象、同一条未发草稿；不声称程序识别了轮次。 |

只有`applied=true`时，表达要求进入`output_contract.expression_instructions`，`no_question`才会在当前约定上收紧问号检查。未生效的`constraints`与`expression_instructions`为空，不把旧要求当成仍有效的建议。等待、停止、核对、取消和边界要求仍优先；不改变路由或当前事实。

用户明确给出的当前新要求与通用口吻偏好继续按其适用范围执行；失效的只是旧草稿的局部要求。这些编号并不证明真实读图、原话内容或草稿身份，缺失绑定不意味着整轮不能回复。助手先用已有上下文核准，不能将内部字段缺口变成反复提问或私人建档。

结构化入口核对应消息并合并适用约束，不改变原事实和路由；等待、停止或核对优先，不能借修改草稿补发。`no_question`会收紧现有问号检查；短不短、自然与否、是否还有调侃、是否真实仍须人工判断，不是自动语言评测。原话、候选成品和身份留在当前对话，不加入上述结构，也不提交公开仓库。

示例见[EXAMPLE_REQUEST.json](EXAMPLE_REQUEST.json)，完整流程见[RUNBOOK.md](RUNBOOK.md)。
