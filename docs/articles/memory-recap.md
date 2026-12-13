# 会话不再从零开始：记忆回顾（memory-recap）把上下文压缩变成主动交接

## 一、你有没有这样的经历

AI 帮你改了一下午代码，方向反复变了三四次，最后一次提交终于对了。第二天打开新会话，AI 又从「请问你要做什么」开始——你昨天改了什么、为什么改、改到哪了，全没了。

上下文压缩是被动的、有损的。你没法控制 AI 记住什么、忘掉什么。

问题不在 AI 记性不好，而在**没有人替你主动留下「新会话必读的锚点」**。

于是有了 **记忆回顾（memory-recap）**：会话结束时，AI 主动帮你提炼一份极简交接，下次开头读它，直接续上昨天的进度。

```
一句话触发：记忆回顾：交接
```

## 二、它到底能做什么

记忆回顾不是记忆系统——它是**会话收尾 + 分发中枢**。核心理念：**Compaction is not memory**（上下文压缩不等于记忆）。

### 3 层渐进披露

一份 HANDOFF.md，不是大段流水账，而是 3 层结构：

| 层级 | 内容 | 字数 |
|---|---|---|
| **第 1 层：极简摘要** | 新会话必读——一句话现状 + 一句话下一步 | ≤300 字 |
| **第 2 层：关键事件** | 按项目分节：发布 / 修复 / 决策 / 坑（每桶 ≤8 条） | 按事件 |
| **第 3 层：产物指针** | 只存文件路径 + 行号（不存 diff 内容） | 按产物 |

**加上 frontmatter 元数据 + 待办清单**，共五块。下次会话开头读第 1 层就够了，需要细节再展开第 2、3 层。

### 思路转变硬要求

你中途改过主意？必须记「原→转」——比如「原本用 CSS 动画，改成 JS 驱动」。**防止新会话按旧方案干活**。

### 分发不复制

记忆回顾本身只存指针，不复制内容：

| 可复用的东西 | 去向 |
|---|---|
| 好提示词 | 问你确认后 → 锦囊（prompt-pouch） |
| 关键决策 | → decision-log（只留引用） |
| 长期偏好 | → preferences.md 单独存 |

**它不替你记所有东西——它决定什么该留在快照、什么该分发到别的工具。**

## 三、写流程三段式

```
AI 出初稿 → 你确认/修改 → 才落盘
```

1. **初稿阶段**：AI 先提炼，**不落盘**，提 2-3 个英文 slug 候选（如 `skillforge-1333-logo`）；
2. **确认阶段**：你看初稿，改内容、选 slug；
3. **落盘阶段**：写入 `DIR/<project>/<slug>-v<N>/`（`<project>` 取 git 仓库目录名，同一任务续做就 `vN+1`，**不新开 slug**）。

**为什么不能直接落盘**：防止 AI 自作主张把流水账塞进快照。你过目，才写。

## 四、产物结构

### HANDOFF.md（AI 读写）

```markdown
---
slug: skillforge-1333-logo
date: 2026-12-13
version: 1
---

# 一句话现状
workdock logo 已升级为灯塔归航动画，本地提交 fe7f8c7 + d5deaae，待 npm publish。

# 思路转变
原：小船从左划向右 → 转：小船从右远外划向左灯塔（更真实的归航场景）

# 关键事件
## 发布
- 1.3.59: memory-recap 完整重设计
- 1.3.60: workdock 壳标题栏 + 空态兜底（发布中）

## 坑
- path morph 浏览器兼容性差 → 改用 JS requestAnimationFrame
- transform-box: fill-box 导致旋转中心算错 → 改 view-box

# 产物指针
- workdock/resources/assets/logo.svg（灯塔归航 SVG 源）
- workdock/resources/reference.html#L158-L276（顶栏 inline SVG）

# 待办
- [ ] npm publish 1.3.60
- [ ] 验证 skill-forge --version
```

### HANDOFF.html（你浏览器看/编辑）

![记忆回顾观感版：五主题玻璃拟态](images/memory-recap.png)

*HANDOFF.html 观感版（暖棕金主题，真实页面 + 模拟数据）：顶部「记忆回顾」标题 + 日期副题 + HANDOFF 徽章 + 「复制 / 编辑」按钮；吸顶筛选栏（全部 / 摘要 / 事件 / 提示词 / 产物 / 待办 × 类型筛选 + 关键词搜索，显示 5/5 模块）；第 1 层「极简摘要」——一句话现状 + 「现在能否继续 / 继续需要你」两行 + 思路转变「原 → 转」对照；第 2 层「关键事件」——发布 / 修复 / 决策（引用 decision-log）/ 坑，默认折叠、按需下钻；右下角换肤坞五色圆点。*

### 换主题：同一份快照，换身衣服

![记忆回顾浅色主题（IDEA 白亮）：同一份 HANDOFF 数据的另一种观感](images/memory-recap-light.png)

*同一份 HANDOFF.html 切到「IDEA 白亮」主题：布局与信息层级完全不变，只换配色与阴影——白天看长文更舒服。五套主题（暖棕金 / 深蓝科技 / IDEA 黑亮 / IDEA 白亮 / 薄荷绿）随点随换，选择记在本地，下次打开还是它。*

![记忆回顾初稿弹框：一句话现状 + 思路转变 + 关键事件](images/recap-draft.png)

*AI 初稿弹框（深蓝科技主题）：标题「会话交接快照 · 初稿」+ slug / 日期 / 版本 / 「待确认」状态；① 一句话现状（workdock logo 已升级，待 npm publish）；② 思路转变（原：小船从左划向右 → 转：从右远外划向左灯塔，黄色高亮变更）；③ 关键事件·发布（1.3.59 memory-recap 重设计 / 1.3.60 workdock 壳标题栏 + 空态兜底）；④ 待办（npm publish / 验证版本）。**你过目，才落盘**。*

## 五、触发词体系

**必须带「记忆回顾：」前缀**——单独说「总结一下」不算，避免和日报/整理代码混淆。

| 你说的话 | 它做什么 |
|---|---|
| 「记忆回顾：交接」 | 提炼当前会话快照 |
| 「记忆回顾：接着上次的」 | 读最近一份 HANDOFF 续上 |
| 「记忆回顾：把这个加进快照」 | 追加一条事件到现有快照 |
| 「记忆回顾：记住这个偏好」 | 存长期偏好到 preferences.md |
| 「记忆回顾：打开观感版」 | 浏览器打开 HANDOFF.html |

## 六、回炉机制（升级保护）

模板升级时，旧产物不会丢：
- **浅升级**：只换 CSS/JS（不改内容）
- **深升级**：按新模板重建（先 `.bak-时间戳` 备份，滚动留 3 份）
- 输出「已升级 / 手改保留 / 失败」三段报告

**你手改过的部分，不会被覆盖。**

## 七、上手三步

1. 会话结束时说「记忆回顾：交接」；
2. AI 出初稿，你确认/修改；
3. 落盘到 `DIR/skillforge/memory-recap-v4/`（vN 按同一任务递增），下次开头读它。

## 八、写在最后

记忆回顾不是让 AI 记住所有事——它是**主动留下「新会话必读的锚点」**。3 层渐进披露，你只看 300 字就能续上昨天的进度。

**会话结束不是终点，是下次的起点。**

---

> **安装**：`npm i -g skill-forge-hub && skill-forge init`，装本技能时勾选 `memory-recap`（或直接说「装 memory-recap」）
> **仓库**：[GitHub](https://github.com/windfallsheng/SkillForge) · [Gitee](https://gitee.com/windfullsheng/skill-forge) · [全部技能总览](https://github.com/windfallsheng/SkillForge/blob/main/docs/articles/skillforge-intro.md)

关联阅读：
- [锻造 AI 手艺：SkillForge，把重复劳动锻成一句指令就能复用的技能](https://github.com/windfallsheng/SkillForge/blob/main/docs/articles/skillforge-intro.md)
- [妙计入囊：把用过的好提示词，真正留下来（prompt-pouch）](https://github.com/windfallsheng/SkillForge/blob/main/docs/articles/prompt-pouch.md)
