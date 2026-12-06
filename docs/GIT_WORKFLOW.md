# Git 协作流程与冲突演练

> 本文档对应实验要求中的「分支隔离开发、清晰的提交记录、真实处理一次合并冲突」。
> 命令以 Gitee 为例，GitHub 的用法完全相同。

---

## 1. 分支模型

```text
main ─────●────────●────────●────────●────────●───→  可运行、可演示
           \      /          \      /          \
            ●────●            ●────●            ●     功能分支（PR 合并）
        feature/core      feature/ui       docs/design
```

| 分支 | 用途 | 生命周期 |
| --- | --- | --- |
| `main` | 稳定版本，随时可 `python main.py` | 长期 |
| `docs/design` | 需求与设计文档 | 合并后删除 |
| `feature/core` | ASCII 编码、校验位、单元测试 | 合并后删除 |
| `feature/ui` | 深色主题、布局、表格与日志 | 合并后删除 |
| `feature/animation` | 逐位动画、点击翻转、随机噪声 | 合并后删除 |
| `docs/readme` | README、截图、AI 日志 | 合并后删除 |

**规则**

1. 不在 `main` 上直接开发；
2. 每个分支只做一件事，名字用 `类型/主题`；
3. 合并前先 `git pull --rebase origin main`，保持线性历史；
4. 通过 Pull Request 合并，至少 1 人 Review；
5. 合并后删除远端分支。

---

## 2. 提交信息规范（Conventional Commits）

```text
<类型>(<范围>): <简短描述>

<可选：为什么要改，解决了什么问题>
```

| 类型 | 含义 | 示例 |
| --- | --- | --- |
| `feat` | 新功能 | `feat(core): 实现 ASCII 编码与奇偶校验位计算` |
| `fix` | 修复缺陷 | `fix(ui): 修复奇校验切换后判定错误的问题` |
| `docs` | 文档 | `docs(readme): 补充运行截图与团队分工` |
| `test` | 测试 | `test(core): 覆盖 0–127 全码值的奇偶性` |
| `style` | 格式（不影响逻辑） | `style(theme): 统一按钮圆角与配色` |
| `refactor` | 重构 | `refactor(app): 拆分发送状态机` |
| `chore` | 构建 / 杂项 | `chore: 添加 .gitignore` |

一次提交只做一件事；提交信息用中文写清楚「做了什么」，不要写 `update`、`fix bug`。

---

## 3. 日常开发流程

### 3.1 第一次克隆

```bash
git clone https://gitee.com/your-team/ascii-parity-simulator.git
cd ascii-parity-simulator
git config user.name  "你的名字"
git config user.email "你的邮箱"
```

### 3.2 开分支开发

```bash
git switch main
git pull --rebase origin main
git switch -c feature/core

# 写代码……
python -m unittest discover -s tests -v

git add src/ascii_parity/core.py tests/test_core.py
git commit -m "feat(core): 实现 ASCII 编码与奇偶校验位计算"
git push -u origin feature/core
```

### 3.3 提交 Pull Request

1. 打开仓库页面，点击「新建 Pull Request」；
2. 源分支选 `feature/core`，目标分支选 `main`；
3. 标题与提交信息一致，描述里写：
   - 做了什么；
   - 怎么验证（命令 / 截图）；
   - 影响范围；
4. 指定 1–2 名 Reviewer；
5. Review 通过后选择 **Squash and merge** 或 **Merge commit**（小组统一即可）。

### 3.4 Code Review 清单

- [ ] 能本地运行，`python main.py` 无报错；
- [ ] 新增逻辑有对应的单元测试，且全部通过；
- [ ] 没有把调试代码、临时文件、个人路径提交进来；
- [ ] 命名清晰，核心函数有类型注解与中文注释；
- [ ] UI 改动附带截图；
- [ ] 没有直接提交 AI 生成但未验证的代码。

---

## 4. 合并冲突演练（课程要求）

> 目标：人为制造一次冲突，在 VS Code 中识别 `<<<<<<<` 标记，协商保留正确代码，
> 完成合并并把解决过程记录到提交历史中。

### 4.1 制造冲突

两名成员分别从 `main` 拉出分支，修改**同一文件的同一行**（例如主窗口宽度）：

```bash
# 成员 A
git switch -c feature/ui-width-a
# 把 app.py 中的 self.geometry("1200x700") 改成 "1280x720"
git commit -am "style(ui): 加宽主窗口到 1280"
git push -u origin feature/ui-width-a

# 成员 B（从旧 main 拉出）
git switch main
git switch -c feature/ui-width-b
# 把同一行改成 "1200x760"
git commit -am "style(ui): 调整主窗口高度到 760"
git push -u origin feature/ui-width-b
```

先把 A 合并进 `main`，再让 B 更新并合并：

```bash
git switch main
git pull --rebase origin main
git merge --no-ff feature/ui-width-a
git push origin main

git switch feature/ui-width-b
git fetch origin
git rebase origin/main
# 此时出现冲突：CONFLICT (content): Merge conflict in src/ascii_parity/app.py
```

### 4.2 在 VS Code 中解决

打开冲突文件，会看到：

```text
<<<<<<< HEAD
        self.geometry("1280x720")
=======
        self.geometry("1200x760")
>>>>>>> feature/ui-width-b
```

处理步骤：

1. 与对方沟通：屏幕是 1280×800，宽度 1280 会贴边，最终保留 **1200×720**；
2. 点击「Accept Incoming Change」或直接编辑，删除 `<<<<<<<`、`=======`、`>>>>>>>` 三行；
3. 保存后运行程序确认窗口正常；
4. 继续 rebase：

```bash
git add src/ascii_parity/app.py
git rebase --continue
python main.py          # 验证
git push --force-with-lease origin feature/ui-width-b
```

5. 在 Gitee 上发起 PR，描述中附上冲突截图与最终取值理由。

### 4.3 冲突记录留痕

- 保留 `git log --graph --oneline --all` 的截图；
- 在 PR 描述中写清楚「冲突文件 / 冲突原因 / 最终方案」；
- 合并提交信息示例：

```text
merge: 合并 feature/ui-width-b 并解决主窗口尺寸冲突

冲突文件：src/ascii_parity/app.py
最终取值：1200x700（兼顾 1280x800 笔记本与 1920x1080 投影）
```

### 4.4 避免冲突的习惯

- 按模块拆分支，避免多人同时改 `app.py` 的同一区域；
- 小步提交、频繁 `git pull --rebase`；
- 公共常量（窗口尺寸、颜色）集中放在 `theme.py` / 文件顶部，减少交叉修改。

---

## 5. 建议的提交历史

| # | 提交信息 | 涉及文件 |
| --- | --- | --- |
| 1 | `chore: 初始化仓库，添加 README 与 .gitignore` | `README.md`、`.gitignore` |
| 2 | `docs: 完成需求与设计文档初稿` | `Project_Requirements_and_Design.md` |
| 3 | `feat(core): 实现 ASCII 编码与奇偶校验位计算` | `core.py` |
| 4 | `test(core): 覆盖 0–127 全码值与单/双比特翻转` | `test_core.py` |
| 5 | `feat(ui): 搭建深色主题主窗口与三栏舞台` | `app.py`、`theme.py` |
| 6 | `feat(ui): 增加字符帧表格与校验日志` | `app.py` |
| 7 | `feat(animation): 实现逐位传输与点击翻转` | `app.py` |
| 8 | `fix(ui): 修复奇校验切换后判定错误` | `app.py`、`core.py` |
| 9 | `docs: 补充 AI 提示词记录` | `AI_Prompts_Log.md` |
| 10 | `docs(readme): 添加运行截图与团队分工` | `README.md`、`assets/` |
| 11 | `merge: 合并 feature/ui 并解决窗口尺寸冲突` | `app.py` |
| 12 | `chore: 发布 v1.0.0` | `LICENSE`、`README.md` |

查看历史：

```bash
git log --graph --oneline --decorate --all
git log --stat --since="4 weeks ago"
```

---

## 6. 常见问题

**Q：`git push` 被拒绝（non-fast-forward）怎么办？**

```bash
git pull --rebase origin main
# 解决可能的冲突后
git push
```

**Q：rebase 过程中想放弃？**

```bash
git rebase --abort
```

**Q：已经 push 的分支 rebase 后推不上去？**

使用 `git push --force-with-lease`，不要用 `--force`，避免覆盖他人提交。

**Q：误把大文件 / 虚拟环境提交了？**

```bash
git rm -r --cached .venv
echo ".venv/" >> .gitignore
git commit -m "chore: 移除误提交的虚拟环境"
```
