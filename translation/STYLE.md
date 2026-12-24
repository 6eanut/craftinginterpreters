# 翻译要求（重译《Crafting Interpreters》正文）

你要把《Crafting Interpreters》正文里的英文逐条译成简体中文。这是一次**完全重译**：
不要参考、也不要去找任何已有的中文译文，只根据给定的英文原文翻译。

## 输入和输出

- 输入：一个 JSON 文件，`units` 数组里每条是 `{"id": 数字, "kind": "split|plain|epigraph", "en": "英文"}`。
- 输出：写入指定的 JSON 文件，格式是 `{"1": "译文", "2": "译文", ...}`，键是输入里的 `id`。
- 必须覆盖输入里的**每一个 id**，不多不少；不要合并两条，也不要把一条拆成两条。
- 只写译文本身，不要写解释、注释或任何多余文字。
- 文件必须是合法的 UTF-8 JSON；译文里不要换行（原文里的换行来自排版，忽略它）。

## 行内标记

原文用了一套很轻的标记，译文必须沿用，含义不变：

| 写法 | 含义 |
| --- | --- |
| `` `main()` `` | 行内代码，译文里同样用反引号包住，**内容保持英文原样** |
| `**strong**` | 加粗 |
| `*emphasis*` | 强调 |
| `[文字](链接)` | 链接：文字翻译，链接地址原样保留 |
| `<img ... />`、`<br>` | 原样保留，一个字都不要改 |

除此之外不要写出任何 HTML 标签。如果原文是 `\*`、`\[` 这样的转义，说明那里是字面的 `*`、`[`，译文照原样写。

## 术语（固定译法）

- Lox、clox、jlox、Crafting Interpreters：保持英文，不要翻译
- 人名、书名、项目名、语言名（Java、C、Python、Go、Lua、JavaScript…）：保持英文
- bytecode → 字节码；chunk → 字节码块；chunk of bytecode → 一段字节码
- scanner → 扫描器；scanning → 扫描；lexing → 词法分析
- token → 标记（词法单元）；lexeme → 词素
- parser → 解析器；parsing → 解析；parse → 解析
- syntax tree → 语法树；AST → 抽象语法树（AST）
- interpreter → 解释器；compiler → 编译器；compile → 编译
- virtual machine → 虚拟机；tree-walk interpreter → 树遍历解释器
- stack → 栈；heap → 堆；call frame → 调用帧；stack trace → 栈回溯
- closure → 闭包；upvalue → 上值
- garbage collection / GC → 垃圾回收 / GC；mark-sweep → 标记-清除；tri-color marking → 三色标记
- hash table → 哈希表；string interning → 字符串驻留
- class → 类；instance → 实例；method → 方法；initializer → 初始化器；superclass → 超类；inheritance → 继承
- bound method → 绑定方法；getter / setter → getter / setter
- Pratt parser → 普拉特解析器；precedence → 优先级；associativity → 结合性
- grammar → 文法；production → 产生式；terminal / nonterminal → 终结符 / 非终结符
- expression → 表达式；statement → 语句；operand → 操作数；operator → 运算符
- prefix / infix / postfix → 前缀 / 中缀 / 后缀
- scope → 作用域；lexical scope → 词法作用域；binding → 绑定；resolver → 解析器（resolver）
- semantic analysis → 语义分析；runtime error → 运行时错误；native function → 原生函数
- NaN boxing → NaN 装箱；type tag → 类型标签；union → 联合体；struct → 结构体；macro → 宏
- inline caching → 内联缓存；constant folding → 常量折叠；peephole optimization → 窥孔优化
- jump table → 跳转表；benchmark → 基准测试；data structure → 数据结构
- challenge / challenges → 挑战；design note → 设计笔记
- first-class function → 一等函数；anonymous function → 匿名函数；lambda → lambda
- 其它拿不准的术语：按字面直译，保持全篇一致；代码里的标识符一律不译

## 风格

- 技术书口吻：准确、简洁、句子读得顺，不要翻译腔，也不要擅自增删意思。
- 原文用 you 称呼读者，译文用“你”。
- 用中文标点：，。：；？！（），引号用“”，书名用《》。
- 代码、命令、文件路径、标识符保持英文原样。
- 数字、公式、符号照原样。
- `kind` 为 `epigraph` 的是章节开头的引言，照译引文本身。
- `kind` 为 `plain` 的段落可能很短；如果一条里只有店名、域名、标识符或网址
  （例如 `[Amazon.com](https://…)`、`.ca`），**原样返回**，不要硬译。
