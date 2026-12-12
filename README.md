# ASCII 码与奇偶校验收发模拟器

计算机科学基础综合实验，我们组选的题目是讲义里的“ASCII 码和奇偶校验的发送和接收”。

项目组：**能跑就是好代码组**。

![运行截图](assets/screenshot.png)

截图里输入的是 `Hello`，第 2 个字符 `e` 在信道中被翻转了一位。接收端数出 5 个 1，是奇数，偶校验不通过，所以报了错。

## 程序结构

![程序架构](assets/architecture.png)

界面层（`app.py`、`theme.py`）只负责显示和交互；编码、校验位计算、校验判定和噪声模拟都放在 `core.py` 里，是不依赖界面的纯函数，可以单独跑单元测试。

## 程序能做什么

输入一段英文（最多 24 个字符），程序会把每个字符编码成 8 位帧：**7 位 ASCII 数据加 1 位校验位**。点“发送”后，数据位从 D6 到 D0 逐位进入信道，最后是校验位 P；接收端收到完整的 8 位，重新数一遍 1 的个数，判断有没有出错。

几个可以动手试的地方：

- 偶校验和奇校验随时切换，校验位、判定规则会一起变；
- 信道里的每一位都能点，点一下翻转，接收端立刻重新判断；
- “随机噪声”按钮会随机翻转一位；
- 表格里能回看每个字符的编码，日志里能看到每一步的计算过程；
- **故意翻转两位**时，校验仍然通过。这是奇偶校验本身的限制，程序不会假装能查出来。

## 运行

需要 Python 3.9 或更高版本。界面用的是 Tkinter，Windows 和 macOS 的 Python 安装包自带，Linux 可能要另外装 `python3-tk`。

```bash
git clone https://github.com/chengdabi/ASCII-.git
cd ASCII-
python main.py
```

Windows 上如果 `python` 命令不可用，可以改用 `py main.py`。

跑单元测试：

```bash
python -m unittest discover -s tests -v
```

一共 20 个用例，正常情况下会全部通过。

文档里的截图是程序自己截的，这一步需要 Pillow：

```bash
pip install pillow
python main.py --screenshot assets/screenshot.png
```

## 使用方法

1. 在输入框里输入文本。只支持可打印 ASCII 字符，输入中文会给出提示。
2. 选择偶校验或奇校验。
3. 点“编码”或按 Enter，下方表格会列出每个字符的帧。
4. 点“发送”或按 Ctrl+Enter，看数据一位一位通过信道。
5. 发送过程中或发送结束后，点信道里的某一位，可以制造一个比特错误。
6. 想回看某一帧，直接点表格里对应的那一行。

快捷键：Enter 编码，Ctrl+Enter 发送，F5 发送。

## 编码规则

ASCII 用 7 位表示 0~127。比如 `A` 是 65，二进制是 `1000001`，数据位里有 2 个 1。

偶校验要求整个 8 位帧里 1 的个数是偶数，所以校验位 P = 2 % 2 = 0，帧是 `10000010`。奇校验要求 1 的个数是奇数，P = 1，帧是 `10000011`。

接收端不关心原来是什么字符，只数收到的 8 位里有几个 1，再看符不符合约定的奇偶性。这也决定了它的能力边界：翻转 1 位、3 位、5 位会改变奇偶性，能发现；翻转 2 位、4 位不改变奇偶性，发现不了。就算发现了，也不知道是哪一位错，更没法纠正。

## 目录结构

```text
ascii-parity-simulator/
├── main.py
├── src/ascii_parity/
│   ├── core.py          # ASCII 编码、校验位、校验判定、噪声，纯函数
│   ├── theme.py         # 配色、字体、按钮和分段控件
│   └── app.py           # 界面、动画、表格、日志
├── tests/test_core.py   # 20 个单元测试
├── assets/              # 运行截图和架构图
├── docs/                # Git 协作流程与课堂演示脚本
├── Project_Requirements_and_Design.md
├── AI_Prompts_Log.md
├── LICENSE
├── requirements.txt
└── README.md
```

## 小组分工

| 成员 | 学号 | 负责内容 |
| --- | --- | --- |
| 成梓聪 | 2610250155 | 组长。需求与设计文档、模块拆分、代码集成、合并冲突处理、答辩 |
| 丁禹铭 | 2610250284 | 核心算法：ASCII 编码、校验位、校验判定、单元测试 |
| 冯耔栋 | 2610250242 | 界面：布局、配色、表格和日志 |
| 王俊皓 | 2610250266 | 交互：逐位传输动画、点击翻转、随机噪声 |
| 陈思涵 | 2610250878 | 文档与测试：README、演示脚本、手工测试、截图排版 |
| 张铭翔 | 2610250235 | 冲突演练：与组长一起制造并解决主窗口尺寸的合并冲突，整理 Git 协作流程 |

## 仓库地址

- GitHub：https://github.com/chengdabi/ASCII-

压缩包里的内容与仓库保持一致，源码、文档、截图与 AI 记录都在仓库中。

## Git 协作

项目按“main 分支保持可运行，功能分支开发，PR 合并”的方式协作。分支怎么开、提交信息怎么写、Pull Request 怎么发，以及课程要求的那次人为冲突怎么制造和解决，都写在 [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md) 里。

```bash
git switch -c 核心代码区
git add src/ascii_parity/core.py
git commit -m "feat(core): 实现 ASCII 编码与奇偶校验位计算"
git push -u origin 核心代码区
```

### 协作记录

仓库目前共 23 次提交（含合并提交），按功能拆到分支开发，通过 Pull Request 合并回 `main`：

| 分支 | 负责内容 | 合并方式 |
| --- | --- | --- |
| `核心代码区` | ASCII 编码、校验位计算、校验判定与单元测试 | PR #1 |
| `界面开发` | 主界面布局、配色、表格与日志 | PR #2 |
| `feature/animation` | 逐位传输动画的间隔与节奏 | PR #3 |
| `docs/readme` | README、需求文档与 AI 使用记录 | PR #4 |
| `feature/ui-width-a` / `feature/ui-width-b` | 人为制造并解决一次合并冲突（主窗口尺寸） | 合并提交 `226b53d` |

课程要求的一次人为合并冲突真的做过一次，过程记在 `docs/GIT_WORKFLOW.md` 第 4 节。张铭翔和组长各从 `main` 拉一条分支：`feature/ui-width-a` 把 `app.py` 里 `_center_window()` 的 `width, height = 1200, 700` 改成 `1280, 720`，`feature/ui-width-b` 把同一行改成 `1200, 760`；先合并 a，再合并 b 时出现 `CONFLICT (content)`，对照 `<<<<<<< HEAD` 标记协商后两边都放弃，恢复成 `1200, 700`。解决冲突的合并提交是 `226b53d`，`git show 226b53d` 可以看到完整过程。


## AI 使用记录

开发过程中主要用 DeepSeek，三次比较有代表性的提示词、AI 的原始输出以及我们改了什么，记录在 [AI_Prompts_Log.md](AI_Prompts_Log.md)。课堂演示的流程和解说词在 [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)。

## 开源协议

MIT License，见 [LICENSE](LICENSE)。
