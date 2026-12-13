# 同一句“你呢”，要看前面问了什么

[看全部短示范](reply-examples.md) · [查案例出处](knowledge-search.md) · [回到实战工作页](../CHAT_GUIDANCE_PLAYBOOK.md)

如果前面聊的是周末有没有空，看到“你呢”就去看 **E024**。这一条教你先回答时间。假设你周六下午有空，可以说“我周六下午有空。”示范里的人周日要上班，这件事跟你无关。

如果前面问的是工作，看 **E023**，说清自己做什么。问的是爱好，才轮到 **E022**。完全没看见前一句，就先回看上下文，别因为练习里写了旧书店，就替自己添个爱好。

## 什么时候会选到哪一条

下面都是虚构练习。先确定当前需要回复，再在同一个场景和方法里选例子。用 `focus` 提炼一小段意思就够了，不要粘贴聊天记录。

| 已核场景 | 短语 | 怎么用 |
| --- | --- | --- |
| 认真提问 | 周末有没有空，你呢 | E024，先核自己的日程 |
| 认真提问 | 问平常是做啥的呀 | E023，答职业，添一个真实细节就够了 |
| 认真提问 | 问工作，也问周末有没有空 | 两个不同问题都命中，只给接法。核准后在同一条里答清楚 |
| 双方在开玩笑 | 她拿时差调侃我刚醒 | E033，接她说的时差，别套猫爪印的玩笑 |
| 双方在开玩笑 | 出门散步 | 没有相近的前情，省掉例句 |
| 吐槽 | 改稿好累，只想吐槽，别给建议 | E043，先让她说完 |
| 想夸作品 | 视频里回头笑，夸气质 | 看过静音片段可以看 E008。只有封面就不写动作 |
| 已取消同行，另有问题待答 | 你呢 | E026，只答仍待回答的事。例子里的展期也得另核 |

`context.previous_question` 可以标明已核实的前一问。时间填 `availability`，职业填 `work`，偏好填 `preference`，地点填 `location`，不清楚用 `unknown`。只有笼统的“你呢”时，旧版的查表示范 E022 仍可作为练习，不代表已经确认问的是爱好。

`context.media` 标注实际看到了什么。`cover` 和 `photo` 只看静态细节，`muted` 还能看动作，`video` 适用于确实看过并听到原声的片段，`unavailable` 不取依赖画面的例子。缺省的 `unknown` 保留练习，不能据此声称看过或听过。短语中写“只有封面”可以进一步收窄范围。给封面加上“夸视频”的标签也看不到动作。

## 同一条还没发，想换个说法

以 E033 为例。第一句拿自己刚睡醒开玩笑，换一个角度可以接“早安”。如果这次要求朴素，就直接承认起得晚。每次只取一条。已经发出后，先重看新一轮的发送方向。

下面只展示本次请求里的 `revision` 部分。编号来自上一次结果的 `teaching_example.variant_id`，不需要存旧草稿。

```json
{
  "revision": {
    "draft_state": "unsent",
    "requested": ["different", "plain", "no_question"],
    "used_variants": ["E033.reply", "E033.alternate"]
  }
}
```

这次会取 `E033.literal`。若它也用过，保留接法，省去示范。换成 `shorter` 时，给了历史就要比最后那句短。同义编号下的相同句子也会去重。历史按使用顺序填写，同一例最多三个编号。多图沿用[本轮规则](../system/CURRENT_TURN.md)核旧稿的 `turn_anchor`，多对象按已选的 `case_key` 隔开。

## 怎样核对返回值

- `example_id` 对应[示范表](reply-examples.md)第一列。`variant_id` 只有实际提供一句练习时才出现。所有示范都标为 `synthetic_not_user_chat`。
- `basis` 给出笔记编号、路径、标题和行号。C 开头的示范另有 `source_move` 说明从原案例借了哪一点。M 开头指向本方法的判断笔记。练习句由本库另写。
- `match` 为 `topic` 时，`reason` 会标出整条标签命中 `exact_topic`、单个短语 `phrase` 或两个词组共同命中 `paired_cues`。顺序不影响两个词组的匹配。
- `route_only` 表示没有直接的主题命中。`default_practice` 是省略短语时的默认练习，`verified_context` 依照优先的已核条件选示范，`previous_example` 延续同一未发稿的示范。遇到 `no_match`、`ambiguous` 或 `media_limit` 时，只给接法和本方法出处。
- 等回复、停止联系或还需核实关键信息时，不提供接话示范。素材不会替你确认事实，也不会自动发出。

## 维护

保留 [80 条短示范](../system/reply_examples.json)的现有编号，新条目顺序追加。在[短语索引](../system/example_match.json)里用同一编号填写首个主题和 `cues`。`together` 的每一组都要从左右两边各命中至少一个词。`refines` 只用于同一前提下明确更具体的主题，例如“只想吐槽”优先于“工作累”。其余冲突不按词数或排列顺序选赢家。可用 `needs` 限定整条示范所需的媒体内容，`sound_variant` 和 `implicit_question` 则只限制一个版本。

```bash
python scripts/reply_examples.py --write
python scripts/reply_examples.py
python -m unittest discover -s tests -p 'test_example_match.py'
python -m unittest discover -s tests -p 'test_reply_examples.py'
```

这些检查核对索引、约束、出处与生成页面。短语匹配依赖人工整理的词表，不会自动理解所有否定、反讽或省略。
