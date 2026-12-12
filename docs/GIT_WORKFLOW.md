# Git 协作流程与冲突演练

> 本文档对应实验要求中的「分支隔离开发、清晰的提交记录、真实处理一次合并冲突」。
> 命令以 GitHub 为例，仓库地址 https://github.com/chengdabi/ASCII- 。

---

## 1. 分支模型

```text
main ─────●────────●────────●────────●────────●───→  可运行、可演示
           \      /          \      /          \
            ●────●            ●────●            ●     功能分支（PR 合并）
        核心代码区        界面开发         docs/readme
```

| 分支 | 用途 | 生命周期 |
| --- | --- | --- |
| `main` | 稳定版本，随时可 `python main.py` | 长期 |
| `核心代码区` | ASCII 编码、校验位、单元测试 | PR #1 合并后保留 |
| `界面开发` | 深色主题、布局、表格与日志 | PR #2 合并后保留 |
| `feature/animation` | 逐位动画、点击翻转、随机噪声 | PR #3 合并后保留 |
| `docs/readme` | README、截图、AI 日志 | PR #4 合并后保留 |
| `feature/ui-width-a` / `feature/ui-width-b` | 冲突演练：同一行窗口尺寸 | 留作冲突记录 |

**规则**

1. 不在 `main` 上直接开发；
2. 每个分支只做一件事，名字用 `类型/主题`；
3. 合并前先 `git pull --rebase origin main`，保持线性历史；
4. 通过 Pull Request 合并，至少 1 人 Review；
5. 合并后的远端分支先保留，方便回看 PR 与冲突记录，答辩结束后再清理。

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

> 早期仓库里还留着 `Add files via upload`、`细节的改动` 两条不规范的信息，是初始化阶段直接在网页上改文件留下的；之后合进 `main` 的提交都按上面的格式写。

---

## 3. 日常开发流程

### 3.1 第一次克隆

```bash
git clone https://github.com/chengdabi/ASCII-.git
cd ASCII-
git config user.name  "你的名字"
git config user.email "你的邮箱"
```

### 3.2 开分支开发

```bash
git switch main
git pull --rebase origin main
git switch -c 核心代码区

# 写代码……
python -m unittest discover -s tests -v

git add src/ascii_parity/core.py tests/test_core.py
git commit -m "feat(core): 实现 ASCII 编码与奇偶校验位计算"
git push -u origin 核心代码区
```

### 3.3 提交 Pull Request

1. 打开仓库页面，点击「新建 Pull Request」；
2. 源分支选 `核心代码区`，目标分支选 `main`；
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
# 把 app.py 里 _center_window() 中的 width, height = 1200, 700 改成 1280, 720
git commit -am "style(ui): 加宽主窗口到 1280"
git push -u origin feature/ui-width-a

# 成员 B（从旧 main 拉出）
git switch main
git switch -c feature/ui-width-b
# 把同一行改成 1200, 760
git commit -am "style(ui): 调整主窗口高度到 760"
git push -u origin feature/ui-width-b
```

先把 A 合并进 `main`，再把 B 合进来：

```bash
git switch main
git merge --no-ff feature/ui-width-a
git push origin main

git switch feature/ui-width-b
git fetch origin
git merge origin/main
# 此时出现冲突：CONFLICT (content): Merge conflict in src/ascii_parity/app.py
```

冲突由合并提交记录：解决冲突后 `git commit` 会生成一条有两个父提交的合并提交，提交信息里写清冲突文件、原因和最终取值，`git log --merges` 可以直接看到。

### 4.2 在 VS Code 中解决

打开冲突文件，会看到：

```text
<<<<<<< HEAD
        width, height = 1280, 720
=======
        width, height = 1200, 760
>>>>>>> feature/ui-width-b
```

处理步骤：

1. 先确认屏幕：1280×800 的笔记本上宽度 1280 会贴边，高度 760 加上标题栏会顶到任务栏，两边都不合适，协商后恢复成 **1200, 700**；
2. 点击「Accept Incoming Change」或直接编辑，删掉 `<<<<<<<`、`=======`、`>>>>>>>` 三行，只留下 `width, height = 1200, 700`；
3. 保存后运行程序确认窗口正常，然后提交合并：

```bash
git add src/ascii_parity/app.py
python main.py                      # 验证窗口
git commit -m "merge: 合并 feature/ui-width-b 并解决主窗口尺寸冲突"
git push origin main
```

4. 合并提交会同时有两个父提交，`git log --graph` 能直接看出分叉与合回的位置。

### 4.3 冲突记录留痕

- 建议保留 `git log --graph --oneline --all` 的截图；
- 合并提交信息写清楚「冲突文件 / 冲突原因 / 最终方案」，当时用的就是下面这条（提交 `226b53d`）：

```text
merge: 合并 feature/ui-width-b 并解决主窗口尺寸冲突

冲突文件：src/ascii_parity/app.py
冲突原因：feature/ui-width-a 与本分支同时修改 _center_window() 里的同一行窗口尺寸
最终取值：1200, 700（1280 宽在 1280x800 笔记本上贴边，760 高会被任务栏挡住）

已删除 <<<<<<< / ======= / >>>>>>> 标记，python main.py 验证窗口正常。
```

### 4.4 避免冲突的习惯

- 按模块拆分支，避免多人同时改 `app.py` 的同一区域；
- 小步提交、频繁 `git pull --rebase`；
- 公共常量（窗口尺寸、颜色）集中放在 `theme.py` / 文件顶部，减少交叉修改。

---

## 5. 查看提交历史

```bash
git log --graph --oneline --decorate --all
git log --stat --since="4 weeks ago"
git log --merges --oneline          # 只看合并提交与冲突处理
```

本仓库的提交不是按某个模板补出来的，上面的命令能直接看到真实历史：初始化、需求文档、三条功能分支各自的提交、四次 PR 合并，以及一次解决冲突的合并提交。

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
