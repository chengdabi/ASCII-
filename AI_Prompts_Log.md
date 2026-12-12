# AI 结对编程记录

开发期间主要用 DeepSeek 的网页版。下面按时间顺序挑三次印象比较深的：一次界面骨架，一次校验算法，一次传输动画。每次都是先提需求，AI 给代码，我们跑，发现问题再改。

## 1. 界面骨架

### 当时想做什么

先把窗口搭出来：上面输入和按钮，中间一块画布，下面表格和日志。没指望 AI 一次做对，主要是想省掉摆控件的时间。

### 怎么问的

> 我们组在做计算机基础的课程实验，要演示 ASCII 码和奇偶校验，想用 tkinter 做一个深色界面的窗口。窗口大概 1200x700，上面放标题、输入框、偶校验/奇校验切换、编码和发送按钮；中间留一块 Canvas 画发送端、信道、接收端；下面左右两栏，左边表格，右边日志。颜色用背景 #0b1220、卡片 #111c2e、强调色 #38bdf8，文字 #e8eefb。只用标准库，代码给完整，加中文注释。窗口拉伸时下面两栏按 3:2 分宽度。

### AI 给的东西

```python
style = ttk.Style()
style.theme_use("default")
style.configure("Treeview", background="#111c2e", rowheight=24)
style.configure("Treeview.Heading", background="#111c2e")

btn = tk.Button(root, text="发送", bg="#38bdf8", fg="#04121f", command=send)
canvas = tk.Canvas(root, width=1200, height=210, bg="#111c2e")
```

### 跑起来发现的问题

| 现象 | 原因 | 怎么改 |
| --- | --- | --- |
| 表格行高没变，表头还是灰的 | `default` 主题不认这些配置 | 换成 `clam` 再设置 |
| 按钮是 Windows 那种凸起样式，蓝色只在按下去时出现 | 系统主题接管了 `tk.Button` | `relief="flat"`、`bd=0`，自己处理鼠标移入移出 |
| 日志里的中文是方框 | 用了 Consolas，里面没有中文字形 | 中文换微软雅黑，二进制和日志用等宽字体，并做回退 |
| 在 1280x800 的笔记本上窗口超出屏幕 | AI 固定写了 1200x840，没算任务栏 | 读 Windows 工作区，限制高度并居中 |

### 改完的样子

```python
style.theme_use("clam")
style.configure("Treeview", rowheight=26, borderwidth=0)

btn = FlatButton(parent, "发送", command, kind="primary", font=self.f_small)
```

窗口高度改成 700，`_center_window()` 里调用 `SystemParametersInfoW(SPI_GETWORKAREA)`，把任务栏的位置让出来。

### 结果

在 1280x800 和 1920x1080 两种分辨率下都试了，窗口完整，表格、按钮、中文显示都正常。

## 2. 校验位和判定

### 当时想做什么

核心算法是项目的根，写错了界面再漂亮也没用。我们让 AI 先写一版，再自己检查。

### 怎么问的

> 帮我们写一个 core.py，做 ASCII 编码和奇偶校验用的，不要 import tkinter。需要这几个函数：encode_char(char, mode)、encode_text(text, mode)、check_parity(bits, mode)、flip_bit(bits, index)、random_bit_error(bits)。字符只接受 0 到 127，超出的要抛异常，异常信息用中文。数据位固定 7 位，D6 在前，校验位 P 放最后。Frame 和 CheckResult 用 dataclass，最好是不可变的。

### AI 给的东西

```python
def parity_bit(data_bits, mode):
    ones = sum(data_bits)
    if mode == "even":
        return ones % 2
    return ones % 2

def check_parity(bits, mode):
    ones = sum(bits)
    return CheckResult(mode, tuple(bits), ones, ones % 2 == 0)

def encode_char(char, mode):
    code = ord(char)
    if code > 255:
        raise ValueError("不是 ASCII 字符")
```

### 哪里不对

1. 奇校验的校验位写反了，应该是 `1 - ones % 2`；
2. `check_parity` 根本没用 `mode`，不管偶校验还是奇校验都按偶数判断；
3. ASCII 上限写成了 255，标准 ASCII 只到 127；
4. 没有处理空字符串和一次传多个字符的情况。

前两个错误在界面上表现为“一切换奇校验就全红”。代码能跑，界面也没报错，如果没测试，很容易以为是界面问题。

### 改完的样子

```python
def parity_bit_for(data_bits, mode):
    validate_mode(mode)
    ones = count_ones(data_bits)
    return ones % 2 if mode == PARITY_EVEN else 1 - ones % 2

def check_parity(bits, mode):
    validate_mode(mode)
    ones = count_ones(bits)
    ok = (ones % 2 == 0) if mode == PARITY_EVEN else (ones % 2 == 1)
    return CheckResult(mode=mode, bits=tuple(bits), ones=ones, ok=ok)
```

另外补了测试，其中一条是把 0 到 127 的所有码值都跑一遍：

```python
for code in range(128):
    data = int_to_bits(code)
    for mode, even in ((PARITY_EVEN, True), (PARITY_ODD, False)):
        total = count_ones(data) + parity_bit_for(data, mode)
        self.assertEqual(total % 2 == 0, even)
```

### 结果

20 个测试全部通过；界面上切到奇校验后，`A` 的帧从 `10000010` 变成 `10000011`，校验通过。

## 3. 逐位传输动画

### 当时想做什么

舞台已经画好了，三组 8 个方块。接下来要让数据一位一位从发送端走到信道，全部到了以后接收端再出结果。

### 怎么问的

> Canvas 上已经画好了三组 8 个位方块。现在写发送动画：点发送后，8 位依次从发送端进入信道，间隔大概 80 毫秒；全部到了以后接收端显示结果；发送期间按钮禁用；支持连续发多帧。不要用 time.sleep 卡住界面，也不要在子线程里直接改控件。

### AI 给的东西

```python
def send_frame(self):
    for i in range(8):
        self.draw_bit(i)
        time.sleep(0.08)
        self.update()

def on_send_click(self):
    threading.Thread(target=self.send_frame, daemon=True).start()
```

### 哪里不对

| 问题 | 现象 |
| --- | --- |
| `time.sleep` 在主线程 | 点完发送窗口一秒没反应，拖动会花屏 |
| 子线程直接操作 Canvas | 偶尔报 `RuntimeError: main thread is not in main loop` |
| 没有防重入 | 连点发送会叠好几组动画，位状态对不上 |
| 没处理关闭 | 窗口关了以后回调还在跑，报 `invalid command name` |

### 改完的样子

改成用 `after()` 一位一位排：

```python
def _begin_send(self):
    self.transmitting = True
    self._set_controls_enabled(False)
    self._send_pos = 0
    self._send_next()

def _reveal_bit(self, index):
    if not self.transmitting:
        return
    if index >= 8:
        self._after(110, self._finish_frame)
        return
    self.revealed = index + 1
    self._paint_cell("channel", index, self.channel_bits[index], active=True)
    self._after(78, lambda: self._reveal_bit(index + 1))
```

（上面是当时的写法，后来在 PR #3 里把间隔从 78 调到 70，现在对应 `app.py` 里的 `self._after(70, lambda: ...)`。）

发送期间禁掉编码、发送、清空，信道还能点，方便边发边制造噪声。关闭窗口时把挂起的 `after` 全部取消。

### 结果

连点发送十几次也只启动一次动画；发送中拖动窗口不花屏；关闭窗口没有异常输出。

## 4. 几点体会

AI 写结构性的东西很快，dataclass、布局、日志格式化基本一次就能用。但边界条件很容易错，奇校验取反、ASCII 上限、空输入、下标越界这几个问题都是测试抓出来的。

提示词里把“不要做什么”写清楚，比事后返工省事。第一次没说不能用 `sleep`，它就用了；第二次明确写了，方案才正常。

我们前后大概问了二十多次，真正一次就能用的不到一半。剩下的都是跑一遍、看日志、改一改，再问。记录里保留了这些错误，因为老师说要看我们有没有识别和修正 AI 的问题，而不是只看最后代码。
