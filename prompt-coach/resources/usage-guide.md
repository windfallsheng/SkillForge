# 提示词教练使用指南

「提示词教练」是一个教你**自己把提示词写好**的技能：用你自己的真实输入当教材，示范改写 → 讲原理 → 出题练习 → 确认掌握 → 记录进度，下次从断点继续。配套还有一个可视化「教练台」页面（学习进度 / 模板库 / 画像 / 案例库）。

## 怎么开始学（触发词分类，对号入座）

教练**只在你说出明确学习意图时**出现，绝不主动插话。你的说法分四类：

**一、学习词（唯一可靠触发，直接开始教学）**
- 「教我写提示词」「我想学提示词」「带我练练提示词」
- 「继续学提示词」——从上次进度断点继续
- 「诊断我的提示词水平」「看看我差在哪」「这课学到哪了」
- 「学学怎么跟 AI 沟通」

**二、优化词（归预检，教练不接）**
- 「帮我看看这段提示词哪里不好」「提示词怎么改」「帮我改改这句话」「优化这段提示词」「预检一下」
- 这类是「帮我整好再用」，不是「学」→ 用 /prompt-prep

**三、轻问分流（拿不准时）**
- 「为什么 AI 没理解我这句话」→ 教练先轻问一句：「想弄懂为什么」归教练；「帮我改好」归预检

**四、都不触发（正常完成任务即可）**
- 写代码 / 写文档 / 翻译等日常任务，没有学习词绝不插播教学

## 学习路径（7 个概念）

说清目标 → 给足上下文 → 补约束边界 → 指定输出格式 → 给示例引导 → 拆复杂任务 → 迭代反馈

教练会先诊断你的水平，从薄弱的概念开始；每轮只教一个概念、只问 1-2 个选择题式问题，掌握了才进下一个，不赶进度。

## 教练台页面

说「打开教练台」即可部署并打开（首次自动初始化数据；页面带锦囊同款四层科技氛围与五套主题换肤坞——右下角五色点随点随换、记忆上次选择，还有回到顶部按钮；标题栏滚动隐藏——页面下滑标题栏自动滑出、上滑立即呼出、回顶强制显示）：
- **学习路径**：7 概念进度可视化（待学/在学/已掌握），薄弱点标注；全部掌握后可「开启下一轮」进阶复学（第 1 轮入门 → 第 2 轮进阶 → 第 3 轮起高级，已完成轮次记入历史）；概念卡片上的备注（虚线文字）可点开弹框看完整备注
- **模板库**：系统预置 20 条模板（写作输出 4 / 沟通协作 3 / 规划执行 2 / 复盘成长 2 / 提问艺术 1 / 技术向 8，每条「上下文/约束/格式」三要素 + 为什么有效 + { 变量}）；分类筛选、预置/我的徽章、「↱ 派生副本」另存编辑、「★ 设为默认」同类互斥、「↺ 恢复预置」找回删掉的预置/样例模板；预检存下的模板统一在这里管理（浏览/👁 详情（ 全文滚动 + 全屏查看）/复制/编辑/删除/导出导入 JSON/👍👎 点赞点踩（点击即记入效果反馈，教练智能推荐时会参考））；内置「精选模板」区——业内高频套路点「＋ 加入」一 键收进库、点「👁 详情」先看全文再决定；「锦囊推荐」横幅直达锦囊管理台（分组/搜索/变量/收藏）——按钮走星港发射台统一打开（星港在运行则直达锦囊入口，否则引导安装）
- **业内免费资源**：Anthropic / OpenAI / Google 官方提示工程指南、Learn Prompting、promptingguide.ai、Awesome ChatGPT Prompts、Claude 官方提示词库、阿里云百炼等 8 个免费外链，点开即学；数据驱动——存在 `data/resources.json` 时优先读它渲染（想增删改资源跟 AI 说一声即可代笔改 JSON，刷新页面即见）
- **收起/展开**：每个区块标题栏右侧有箭头，点击整条标题栏即可折叠/展开该区块，折叠状态自动记住，下次打开保持
- **画像**：职业/工作内容/输出偏好（预检追问时用它做默认值）
- **案例库**：改写前后对照案例，随时翻看；卡片「👁 详情」弹框大版对照改写前后 + 要点 + 全屏 + 复制全文

## 与提示词预检的分工（分界表）

| 你的意图 | 找谁 | 典型说法 |
|:---|:---|:---|
| 想**学**怎么写好 | 教练（本技能） | 教我写提示词 / 继续学提示词 / 诊断我的提示词水平 |
| 只想**用**，把这次输入整好再执行 | /prompt-prep | 帮我看看这段提示词哪里不好 / 提示词怎么改 / 预检一下 |

两者共享画像与模板库，教练台统一管理。分不清时教练轻问一句：「你是想学怎么改进提示词，还是只想把这次任务做完？」选了「只想做完」就绝不切入教学。

## 模板系统怎么用

| 用法 | 怎么说 | 行为 |
|:---|:---|:---|
| **直接套用** | 「写个周报」「用 XX 模板写日报」 | 按场景匹配模板执行，{变量} 自动填充 |
| **默认模板** | （什么都不指定） | 自动套该类 ★ 默认模板，并告知「按你设的默认模板【XX】来」 |
| **临时选择** | 「这次临时用【XX】模板」 | 只本次会话生效，不落盘 |
| **列出选择** | 「列出所有模板」 | 分六类列全清单（名称 / 分类 / 是否默认），你挑一个 |
| **沉淀自己的** | 「把这次写法存成模板」 | 按三要素整理后入模板库用户库 templates.user.json（用户模板，可编辑/设默认） |

系统预置 20 条（六类），删了可用「↺ 恢复预置」找回；预置模板可直接「↱ 派生副本」改成自己的版本。

### 专业模板包（分享码一键导入）

预置 20 条里技术向占 8 条，财务/营销/项目等专业场景留白。这里备了三个专业模板包（各 3 条，已按「上下文/约束/格式」三要素写好、{占位符} 现成）：复制包码 → 教练台工具栏「⚡ 导入分享码」粘贴，整包入库（按名去重，重名自动跳过并告知）。

**财务分析包**（月度经营分析 / 成本差异分析 / 预算编制）：
```
ppc1.eyJ2IjozLCJwYWNrIjoxLCJ0ZW1wbGF0ZXMiOlt7Im5hbWUiOiLmnIjluqbnu4_okKXliIbmnpAiLCJjYXRlZ29yeSI6IndyaXRpbmciLCJ0YWdzIjpbIui0ouWKoSIsIue7j-iQpeWIhuaekCIsIuaciOaKpSJdLCJwbGFjZWhvbGRlcnMiOlsi5pys5pyf5pWw5o2uIiwi5a-55q-U5pyf5pWw5o2uIiwi6aKE566X55uu5qCHIl0sImJvZHkiOiLor7fln7rkuo7ku6XkuIvmlbDmja7lgZrmnIjluqbnu4_okKXliIbmnpDjgIJcbuOAkOS4iuS4i-aWh-OAkeacrOacn-aVsOaNru-8mnvmnKzmnJ_mlbDmja5977yb5a-55q-U5pyf5pWw5o2u77yae-WvueavlOacn-aVsOaNrn3vvJvpooTnrpcv55uu5qCH77yae-mihOeul-ebruagh33jgIJcbuOAkOe6puadn-OAkee7k-iuuuWFiOihjO-8jOazouWKqOmhueW_hemhu-aJvuW9kuWboO-8jOS4jee8lumAoOaVsOaNruOAglxu44CQ5qC85byP44CR6L6T5Ye677ya4pGg5qC45b-D57uT6K6677yIMyDlj6XlhoXvvInikaHlhbPplK7mjIfmoIfooajvvIjmnKzmnJ8gdnMg5a-55q-U5pyfIHZzIOebruagh--8ieKRouazouWKqOW9kuWboO-8iOaMieW9seWTjeWkp-Wwj-aOkuW6j--8ieKRo-S4i-aciOW7uuiuruWKqOS9nOOAgiIsIndoeSI6IuS4ieautem9kOS6hiBBSSDkuI3njJzlj6PlvoTvvIzkuqflh7rlj6_nm7TmjqXov5vmnIjmiqUifSx7Im5hbWUiOiLmiJDmnKzlt67lvILliIbmnpAiLCJjYXRlZ29yeSI6InJldmlldyIsInRhZ3MiOlsi6LSi5YqhIiwi5oiQ5pysIiwi5beu5byC5YiG5p6QIl0sInBsYWNlaG9sZGVycyI6WyLlrp7pmYXmiJDmnKwiLCLmoIflh4bmiJDmnKwiXSwiYm9keSI6IuW4ruaIkeWBmuaIkOacrOW3ruW8guWIhuaekOOAglxu44CQ5LiK5LiL5paH44CR5a6e6ZmF5oiQ5pys77yae-WunumZheaIkOacrH3vvJvmoIflh4Yv6aKE566X5oiQ5pys77yae-agh-WHhuaIkOacrH3jgIJcbuOAkOe6puadn-OAkeW3ruW8guW_hemhu-aLhuWIsOmHj-W3ruS4juS7t-W3ru-8jOaJvuS4jeWIsOagueWboOWwseaYjuivtOOAjOaVsOaNruS4jei2s-OAjeOAglxu44CQ5qC85byP44CR6L6T5Ye677ya4pGg5beu5byC5oC76KeI6KGo77yI6YeR6aKdL-W5heW6pu-8ieKRoemHj-W3riB2cyDku7flt67mi4bop6PikaLlt67lvILmoLnlm6DmuIXljZXikaPmlLnov5vlu7rorq7vvIjluKbotKPku7vpg6jpl6jvvInjgIIiLCJ3aHkiOiLlvLrliLbmi4bph4_lt67ku7flt67vvIzpgb_lhY3jgIzmiJDmnKzotoXkuobjgI3kuIDlj6XluKbov4cifSx7Im5hbWUiOiLpooTnrpfnvJbliLYiLCJjYXRlZ29yeSI6InBsYW5uaW5nIiwidGFncyI6WyLotKLliqEiLCLpooTnrpciLCLnvJbliLYiXSwicGxhY2Vob2xkZXJzIjpbIumihOeul-WRqOacnyIsIuS4muWKoeiuoeWIkiIsIuWOhuWPsuaVsOaNriIsIue6puadn-adoeS7tiJdLCJib2R5Ijoi5biu5oiR57yWIHvpooTnrpflkajmnJ99IOmihOeul-OAglxu44CQ5LiK5LiL5paH44CR5Lia5Yqh6K6h5YiS77yae-S4muWKoeiuoeWIkn3vvJvljoblj7Lln7rmlbDvvJp75Y6G5Y-y5pWw5o2ufe-8m-e6puadn-adoeS7tu-8mnvnuqbmnZ_mnaHku7Z944CCXG7jgJDnuqbmnZ_jgJHliIbpobnliJflh7rjgIHpooTnlZnlvLnmgKfnqbrpl7TjgIHpo47pmanljZXni6zpooTnlZnjgIJcbuOAkOagvOW8j-OAkei-k-WHuu-8muKRoOWIhumhuemihOeul-ihqO-8iOenkeebri_ph5Hpop0v5L6d5o2u77yJ4pGh5by55oCn56m66Ze06K-05piO77yIwrEl77yJ4pGi6aOO6Zmp6aKE55WZ6aG54pGj5LiO5Y6G5Y-y5Z-65pWw55qE5a-55q-U6K-05piO44CCIiwid2h5Ijoi5YiG6aG5K-W8ueaApyvpo47pmankuInmrrXlvI_vvIzpooTnrpfkuIDmrKHov4flrqEifV19
```

**营销文案包**（卖点提炼 / 社媒推广文案 / 客诉安抚话术）：
```
ppc1.eyJ2IjozLCJwYWNrIjoxLCJ0ZW1wbGF0ZXMiOlt7Im5hbWUiOiLljZbngrnmj5DngrwiLCJjYXRlZ29yeSI6IndyaXRpbmciLCJ0YWdzIjpbIuiQpemUgCIsIuWNlueCuSIsIuivneacryJdLCJwbGFjZWhvbGRlcnMiOlsi5Lqn5ZOB5L-h5oGvIiwi55uu5qCH5Lq6576kIiwi5L2_55So5Zy65pmvIl0sImJvZHkiOiLluK7miJHmiorkuqflk4HljZbngrnmj5DngrzmiJDor53mnK_jgIJcbuOAkOS4iuS4i-aWh-OAkeS6p-WTgeS_oeaBr--8mnvkuqflk4Hkv6Hmga9977yb55uu5qCH5Lq6576k77yae-ebruagh-S6uue-pH3vvJvkvb_nlKjlnLrmma_vvJp75L2_55So5Zy65pmvfeOAglxu44CQ57qm5p2f44CR5Y2W54K54omkMyDkuKrjgIHmr4_kuKrkuIDlj6Xor53vvIznpoHmraLoh6rlpLjlvI_lvaLlrrnor43vvIjjgIzpoqDopoYv5p6B6Ie044CN77yJ44CCXG7jgJDmoLzlvI_jgJHovpPlh7rvvJrikaDmoLjlv4PljZbngrkgMS0zIOS4qu-8iOeXm-eCueKGkuWNlueCueKGkuivgeaNru-8ieKRoeavj-S4quWNlueCueS4gOWPpeWcuuaZr-ivneacr-KRouS4gOWPpeS6uue-pOmAgumFjeivtOaYjuOAgiIsIndoeSI6IueXm-eCuS3ljZbngrkt6K-B5o2u5LiJ6KeS77yM6K-d5pyv5pyJ5o2u5Y-v5L6dIn0seyJuYW1lIjoi56S-5aqS5o6o5bm_5paH5qGIIiwiY2F0ZWdvcnkiOiJ3cml0aW5nIiwidGFncyI6WyLokKXplIAiLCLmlofmoYgiLCLnpL7lqpIiXSwicGxhY2Vob2xkZXJzIjpbIuW5s-WPsCIsIua0u-WKqOS_oeaBryIsIuebruagh-S6uue-pCIsIumjjuagvCIsIuWtl-aVsCJdLCJib2R5Ijoi5biu5oiR5YaZIHvlubPlj7B9IOaOqOW5v-aWh-ahiOOAglxu44CQ5LiK5LiL5paH44CR5rS75YqoL-S6p-WTge-8mnvmtLvliqjkv6Hmga9977yb55uu5qCH5Lq6576k77yae-ebruagh-S6uue-pH3vvJvmnJ_mnJvpo47moLzvvJp76aOO5qC8feOAglxu44CQ57qm5p2f44CR4omke-Wtl-aVsH0g5a2X77yM5bim5LiA5Liq6KGM5Yqo5Y-35Y-s77yM5LiN55So5aS45byg6K-N44CCXG7jgJDmoLzlvI_jgJHovpPlh7ogMyDniYjvvJrikaDotbDlv4PniYjikaHkuJPkuJrniYjikaLovbvmnb7niYjvvIzmr4_niYjpmYQgMyDkuKror53popjmoIfnrb7jgIIiLCJ3aHkiOiLkuInniYjpvZDlj5EgQUIg5rWL77yM5ZOq54mI5pWw5o2u5aW95oqE5ZOq54mIIn0seyJuYW1lIjoi5a6i6K-J5a6J5oqa6K-d5pyvIiwiY2F0ZWdvcnkiOiJjb21tcyIsInRhZ3MiOlsi6JCl6ZSAIiwi5a6i5pyNIiwi5a6i6K-JIl0sInBsYWNlaG9sZGVycyI6WyLmipXor4nlhoXlrrkiLCLnlKjmiLfmg4Xnu6oiLCLop6PlhrPmlrnmoYgiXSwiYm9keSI6IuW4ruaIkeWGmeWuouivieWbnuWkjeivneacr-OAglxu44CQ5LiK5LiL5paH44CR5oqV6K-J5YaF5a6577yae-aKleivieWGheWuuX3vvJvnlKjmiLfmg4Xnu6rvvJp755So5oi35oOF57uqfe-8m-WPr-aJv-ivuueahOino-WGs-aWueahiO-8mnvop6PlhrPmlrnmoYh944CCXG7jgJDnuqbmnZ_jgJHlhYjlhbHmg4Xlho3op6PlhrPvvIzkuI3mjqjljbjkuI3ovqnop6PvvIzmib_or7rlj6rlhpnog73lgZrliLDnmoTjgIJcbuOAkOagvOW8j-OAkei-k-WHuu-8muKRoOWFseaDheWuieaKmuS4gOWPpeKRoeaWueahiOivtOaYjuKRouihpeWBvy_lkI7nu63liqjkvZzikaPkuIDlj6XlhbPns7vmjL3lm57jgIIiLCJ3aHkiOiLlhbHmg4Ut5pa55qGILeihpeWBv-Wbm-atpe-8jOaKiuaKleivieWPmOWPo-eikSJ9XX0
```

**项目管理包**（项目周报 / 项目风险清单 / 项目复盘）：
```
ppc1.eyJ2IjozLCJwYWNrIjoxLCJ0ZW1wbGF0ZXMiOlt7Im5hbWUiOiLpobnnm67lkajmiqUiLCJjYXRlZ29yeSI6IndyaXRpbmciLCJ0YWdzIjpbIumhueebriIsIuWRqOaKpSIsIuaxh-aKpSJdLCJwbGFjZWhvbGRlcnMiOlsi5pys5ZGo6L-b5bGVIiwi5LiL5ZGo6K6h5YiSIiwi6aOO6Zmp6Zi75aGeIl0sImJvZHkiOiLluK7miJHlhpnpobnnm67lkajmiqXjgIJcbuOAkOS4iuS4i-aWh-OAkeacrOWRqOi_m-Wxle-8mnvmnKzlkajov5vlsZV977yb5LiL5ZGo6K6h5YiS77yae-S4i-WRqOiuoeWIkn3vvJvpo47pmanpmLvloZ7vvJp76aOO6Zmp6Zi75aGefeOAglxu44CQ57qm5p2f44CR57uT6K665YWI6KGM44CB6YeP5YyW5LyY5YWI44CB6aOO6Zmp5b-F5bim5bqU5a-55Lq644CCXG7jgJDmoLzlvI_jgJHovpPlh7rvvJrikaDmnKzlkajnu5PorrrvvIjkuIDlj6XvvInikaHov5vlsZXmmI7nu4bvvIjph4_ljJbvvInikaLpo47pmankuI7pmLvloZ7vvIjnuqLpu4Tnu7_moIfms6ggKyDlupTlr7nvvInikaPkuIvlkajorqHliJLikaTpnIDopoHljY_osIPkuovpobnjgIIiLCJ3aHkiOiLnu5Porror5LiJ6Imy6aOO6ZmpK-WNj-iwg-a4heWNle-8jOiuqeS4iue6pyAzMCDnp5Lor7vlrowifSx7Im5hbWUiOiLpobnnm67po47pmanmuIXljZUiLCJjYXRlZ29yeSI6InBsYW5uaW5nIiwidGFncyI6WyLpobnnm64iLCLpo47pmakiLCLnrqHnkIYiXSwicGxhY2Vob2xkZXJzIjpbIumhueebrumYtuautSIsIuW3suefpemjjumZqSJdLCJib2R5Ijoi5biu5oiR5pW055CG6aG555uu6aOO6Zmp5riF5Y2V44CCXG7jgJDkuIrkuIvmlofjgJHpobnnm67pmLbmrrXvvJp76aG555uu6Zi25q61fe-8m-W3suefpemjjumZqe-8mnvlt7Lnn6Xpo47pmal944CCXG7jgJDnuqbmnZ_jgJHmpoLnjofDl-W9seWTjemHj-WMluaJk-WIhu-8jOavj-adoemjjumZqeW_hemhu-mFjeW6lOWvueetlueVpeS4jui0o-S7u-S6uuOAglxu44CQ5qC85byP44CR6L6T5Ye677ya4pGg6aOO6Zmp55-p6Zi177yI5qaC546Hw5flvbHlk43vvInikaFUT1AzIOmjjumZqeivpui_sO-8iOinpuWPkeadoeS7ti_lvbHlk43pnaIv5bqU5a-577yJ4pGi6LSj5Lu75Lq65YiG6YWN6KGo44CCIiwid2h5Ijoi6aOO6Zmp5LiN6YWN6LSj5Lu75Lq65bCx5Y-q5piv5riF5Y2V77yM6YWN5LqG5omN5piv566h55CGIn0seyJuYW1lIjoi6aG555uu5aSN55uYIiwiY2F0ZWdvcnkiOiJyZXZpZXciLCJ0YWdzIjpbIumhueebriIsIuWkjeebmCIsIuaAu-e7kyJdLCJwbGFjZWhvbGRlcnMiOlsi6aG555uu6IOM5pmvIiwi57uT5p6c5pWw5o2uIiwi6Zeu6aKY5riF5Y2VIl0sImJvZHkiOiLluK7miJHlgZrpobnnm67lpI3nm5jjgIJcbuOAkOS4iuS4i-aWh-OAkemhueebruaDheWGte-8mnvpobnnm67og4zmma9977yb57uT5p6c5pWw5o2u77yae-e7k-aenOaVsOaNrn3vvJvpl67popjmuIXljZXvvJp76Zeu6aKY5riF5Y2VfeOAglxu44CQ57qm5p2f44CR5Y-q5aSN55uY5Y-v5o6n5Zug57Sg77yM5LiN5b2S5Zug5LqO6L-Q5rCU5ZKM5LuW5Lq644CCXG7jgJDmoLzlvI_jgJHovpPlh7rvvJrikaDmgLvkvZPnu5PorrrikaHkuq7ngrnvvIgzIOadoeWGhe-8jOWPr-WkjeWItu-8ieKRouS4jei2s-S4juagueWboOKRo-aUuei_m-aOquaWve-8iOW4puaXtumXtOiKgueCue-8ieKRpOayiea3gOeahOe7j-mqjOOAgiIsIndoeSI6IuS6rueCueWPr-WkjeWItuOAgeS4jei2s-W4puWKqOS9nO-8jOWkjeebmOS4jeiQveepuiJ9XX0
```

## 打开教练台（部署流程，供 AI 执行）

1. **读配置**：user-config.md 的 PAGE_DIR（auto → `~/forge-pages/prompt-coach/`）与 DATA_DIR
2. **初始化**（目录无页面时）：建 `<PAGE_DIR>/` + `<PAGE_DIR>/data/`；拷 `resources/reference.html` → `<PAGE_DIR>/coach.html`（原样复制，不修改样式脚本）；按 `resources/data-format.md` 生成 `data/profile.json`（空画像）/`data/progress.json`（7 概念全 todo）/`data/templates.preset.json` 与 `data/templates.user.json` 不用预生成（页面首次打开自动写入预置库 20 条 + 8 样例、建空用户库，旧单文件自动迁移拆分）/`data/examples.json`（按 `resources/examples.md` 8 条种子）
3. **起服务**：`python3 scripts/serve.py <PAGE_DIR> <PORT>`（默认 8966，占用顺延；serve.py 放技能 scripts/ 目录）
4. **打开**：按平台 open `http://localhost:<PORT>/coach.html`（darwin `open`，win32 `start`）
5. **收尾**：告知访问地址与数据位置；轻提示一次「教练台也可以从星港发射台进入」（用户说不用则静默）
