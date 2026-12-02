# 3D IC、2nm GAAFET 与 CIM 阵列仿真

从器件、阵列到裸片堆叠的研读手册。文献以能支撑建模、读图和复现实验的公开资料为主。论文页面、公开预印本、工具文档和标准入口分别标明。部分 IEEE 全文可能需要机构权限。

配套练习见 [50 道分类问答](questions.md)，沿同一个双裸片 CIM 案例串联架构、签核、器件、阵列和联合验证。

## 1. 先画三张图

| 对象 | 画什么 | 要解决的工程问题 | 成功指标 |
|---|---|---|---|
| 2nm GAAFET | 纳米片、栅、源漏、内侧间隔层和接触的剖面 | 栅能否控制沟道，器件缩放后性能和漏电怎样变化 | I–V、C–V、阈值、亚阈值摆幅、DIBL、导通电流、漏电、自热 |
| CIM | 单元、字线/位线、输入驱动、读出和数字累加 | 如何减少数据搬运，同时维持计算精度与吞吐 | 阵列误差、任务准确率、延迟、面积、能量/MAC |
| 3D IC | 裸片朝向、键合面、电源回流路径和散热路径 | 如何让多片裸片作为一个系统工作并通过签核、测试和量产 | 温度、压降、跨层时序、带宽、应力、良率 |

GAAFET 是晶体管结构，CIM 是计算架构，3D IC 是集成方式。同一系统可以用 GAAFET 工艺做逻辑裸片，把 SRAM CIM 做在另一片裸片上，再垂直键合。GAAFET 的纳米片通常共用同一栅极，构成一个晶体管。CFET 垂直叠放 nFET/pFET，单片顺序 3D 集成在已有器件层上继续形成器件层。本文主要分析已经分别制造的裸片堆叠。2.5D 通常把裸片并排放在中介层或桥接结构上，内部垂直堆叠的 HBM 也可以与逻辑一起置于 2.5D 封装。工艺节点“2nm”也不能直接代入模型充当栅长。[台积电 N2 平台论文入口](https://research.tsmc.com/page/transistor-structure/59.html) · [台积电 3DFabric 平台](https://pr.tsmc.com/english/news/2968)

## 2. 3D IC 团队每天在做什么

典型流程是架构分割 → 选择堆叠与键合工艺 → 裸片及封装协同布局 → 提取寄生和建立热/供电模型 → 做跨裸片签核 → 验证组装、测试与可靠性。每一步都会反过来影响架构。例如提高电源键合点密度可以缓解压降，但会占用可用于信号的面积，还可能改变布线与热路径。高功率逻辑叠逻辑通常优先排查散热和供电，带宽受限的设计还要优先检查跨裸片接口。主导因素应由具体设计的裕量决定。[台积电 SoIC 研究](https://research.tsmc.com/english/research/interconnect/publish-time-2.html) · [台积电与 Ansys 多物理场签核](https://ansys.synopsys.com/en-gb/news-center/press-releases/9-25-24-ansys-tsmc-accelerate-3dic-with-ai)

| 工序 | 输入 | 工程师看什么 | 调什么 |
|---|---|---|---|
| 分割与堆叠规划 | 工作负载、通信矩阵、裸片尺寸、功率预算、工艺和成本 | 带宽/面积、能量/bit、跨层路径、热点、良率敏感性 | 功能分区、裸片顺序和朝向、接口宽度 |
| 寄生提取与 SI | 金属与介质栈、键合点、TSV、RDL、驱动端和回流几何 | R/C 矩阵、按频率和电气长度决定是否用 RLC/S 参数、串扰、眼图或接收裕量 | 接口位置、回流点、间距、缓冲、端接 |
| 跨裸片 STA | 各片时序库、提取后的互连、时钟与约束、温度和电压角 | setup/hold、时钟偏斜、跨片路径余量 | 时钟结构、跨片寄存、buffer、布局 |
| PI 与 EM/IR | 封装至裸片的电源和地网、负载电流波形、去耦、电阻温度模型 | 静态与瞬态压降、PDN 阻抗、各支路电流密度、电迁移风险 | 电源键合点、网格宽度、去耦、供电拓扑、切换时序 |
| 热与电热 | 功率图/随时间的功耗、各层厚度、导热率、界面热阻、冷却条件 | 最高结温、层间温差、达到峰值的时间、不同负载下的温度分布 | 热点错开、层序、散热器、界面材料、功耗调度 |
| 热机械 | 裸片、铜和介质的材料参数、装配与温循条件 | 翘曲、界面应力、局部应变及循环可靠性 | 层厚、材料、键合布局、工艺窗口 |
| 组装验证与测试 | die 边界、坐标变换、接点表、工艺规则、探测与测试可达性 | 对准、开短路、跨片连通性、覆盖率、可修复性和堆叠良率 | 测试通路、冗余、修复策略、预键合筛选 |

### 同样叫 RC，分别在算什么

- **信号 RC**决定节点充放电速度。均匀分布式 RC 线上，单位长度 R、C 固定时，导线自身的一阶延迟量级随长度平方增长。实际路径还包括驱动、接收负载、耦合电容和垂直互连。较短的混合键合路径可以改善跨层延迟，片内长线仍可能主导。快速边沿或较长封装走线要看传播、反射和回流。
- **供电 IR drop**看 VDD 到负载和 VSS 回流的有效路径。静态解可写为 Gv = i。瞬态还要考虑寄生电感、去耦和负载的时间变化。ΔV ≈ L·di/dt 只描述电感贡献。局部去耦的效果要结合其位置、寄生参数和阻抗随频率的变化来判断。
- **热 RC**以热阻描述热流路径、热容描述温升动态。一维均匀材料的近似是 Rth = t/(kA)，单节点稳态近似是 ΔT = P·Rth。堆叠热点涉及横向扩散、层间热耦合及界面和散热器边界。独立给每层乘一个 Rth 会丢掉层间影响。
- **电热耦合**从功率图求温度，把温度回填到漏电、导线电阻和时序模型，再更新功率和压降。温度、压降往往来自带有位置与时间的场或网格。比较最坏情况时要核对热点、低电压和敏感路径是否同时出现。

上述模型分别用于不同尺度。电源/地回路、温度场和时序约束都要核对参考坐标、单位与时间窗。[VoltSpot 供电建模](https://lava.cs.virginia.edu/VoltSpot/) · [EPFL 3D-ICE 热建模](https://www.epfl.ch/labs/esl/research/open-source-tools-datasets/3d-ice/)

### 工艺与标准如何分工

混合键合可同时形成介质与金属接合，适用于细间距垂直接口。微凸点采用另一套连接结构。TSV 穿过硅层，可能用于给某些层引出信号、电源或地，具体取决于裸片朝向与供电路径。晶圆到晶圆和裸片到晶圆的工艺权衡涉及裸片尺寸匹配、吞吐、预筛选与键合良率。3Dblox 表达物理堆叠和逻辑连通，IEEE 1838 定义堆叠测试访问架构。不同流程仍需要具体封装栈、工艺规则和校准模型。[3Dblox 与架构探索](https://pr.tsmc.com/english/news/3070) · [IEEE 1838 标准入口](https://standards.ieee.org/ieee/1838/5073/) · [SoIC 平台论文，IEDM 2024](https://ieeexplore.ieee.org/abstract/document/10873473)

## 3. 2nm GAAFET 团队在做什么

1. **工艺/结构 TCAD**用几何、材料及工艺假设建立器件剖面。关注纳米片厚度和宽度、内侧间隔层、接触电阻与边缘电容。对同一个器件做参数扫描时，每次只改变明确的结构或工艺变量，然后看性能、漏电和寄生怎样一起变。
2. **器件 TCAD**将偏置作为边界条件，求电势、载流子输运，按研究目的加入量子限域、温度相关机制或自热。电子输运常从漂移扩散加修正模型起步。研究接近弹道的输运时需要判断模型适用范围。看 I_D–V_G（线性及对数坐标）、I_D–V_D、C–V、温度图，也看网格和模型变化后结论是否稳定。
3. **紧凑模型提取**让 SPICE 能快速计算大量晶体管。用多组偏置、温度和器件尺寸的数据拟合电流、电荷、电容和寄生项，再用未参与拟合的条件验证。BSIM-CMG 提供模型形式，具体工艺的模型卡、角和统计参数由工艺数据决定。
4. **DTCO 与电路验证**把器件带到 inverter、ring oscillator、标准单元和 SRAM。比较能量、延迟、面积、漏电、读写裕量及变异。分别检查全局工艺角与局部失配。提升单管 I_on 并不保证环振更快，负载电容、接触和片内布线可能抵消收益。

**迁移到 3D IC**时，复用边界条件、网格收敛、参数识别、电热模型及验证思路。裸片级热模型的材料尺度和校准数据需要重新建立。晶体管自热模型与裸片/封装热模型的连接要明确热端口与参考温度，避免重复计入同一段热阻。[Sentaurus Device 文档](https://www.synopsys.com/content/dam/synopsys/silicon-engineering/documents/brochures/sentauras-tcad-brochure.pdf) · [Berkeley BSIM-CMG](https://www.bsim.berkeley.edu/models/bsimcmg/)

## 4. CIM 团队在做什么

先确定**权重存在哪里、乘法在哪里、累加在哪里、精度在哪里损失**。不同 CIM 电路的误差机制差异很大。

| 路线 | 计算怎样发生 | 优先检查 |
|---|---|---|
| 电阻式模拟 CIM（RRAM、PCM 等） | 输入编码为电压或脉冲，电导代表权重，列电流累加。最简理想模型 I_j = Σ_i G_ij·V_i | 行列线 IR drop、器件 I–V 非线性、编程误差、读噪声、随时间漂移、ADC 饱和与量化 |
| SRAM 模拟 CIM | SRAM 存数字权重，借电流、充放电或电荷共享做部分乘加，再读出与量化 | 读扰动、模拟线性度、失配、建立时间、动态范围、温压变化、外围成本 |
| SRAM 数字 CIM | 数字逻辑完成位运算与累加，可能用位串行或并行数据路径 | 活动率、门级时序、累加位宽、存储密度、数据搬运、能耗与吞吐 |
| 混合 CIM | 将不同位宽或不同环节分给模拟阵列和数字逻辑 | 接口开销、误差与精度分配、面积、并行度和控制成本 |

### 从一个 MAC 到完整任务

1. **单元**用 SPICE 或实测表征每一档状态的读电流、写入分布、读扰动和温度依赖。失配、读噪声、编程误差和漂移分别建模。
2. **阵列**加入分布式字线、位线、接入器件、驱动及感测端。这里的 IR drop 会改变各处有效读电压，因此误差依赖输入、权重以及所处位置。阵列扩大后，纯粹用固定幅度白噪声代替这类误差可能得出错误结论。
3. **宏单元**加入位切片、带符号权重编码、ADC/DAC、参考与校准、移位累加。比较不同阵列规模和 ADC 位数在精度、建立时间、能量上的变化。
4. **整芯片与任务**加入数据映射、片上网络、缓存、数字后处理及实际工作负载。记录峰值与持续吞吐、宏与整芯片能效、操作位宽、稀疏性、精度和利用率。不同论文的 TOPS/W 要核对是否计入外围和数据搬运，以及一次乘加按几个 operation 计数。
5. **质量验证**用小阵列的 SPICE 或实测校准行为模型，再用第二组阵列规模、映射方式或温压条件验证。系统模拟扫大量工作负载，遇到异常回到电路波形找物理原因。

**迁移到 3D IC**时，分布式电阻、电容、瞬态、KCL、寄生降阶和跨层校准经验最直接。CIM 阵列线压降影响读出的数值，堆叠 PDN 压降影响供电裕量，也可进一步影响 ADC 参考、逻辑时序和阵列精度。两类压降应各自建网，再在端口交换电流与电压。[IBM AIHWKit 论文](https://pubs.aip.org/aip/aml/article/1/4/041102/2923573/Using-the-IBM-analog-in-memory-hardware) · [IBM 7T 电荷共享 SRAM CIM](https://research.ibm.com/publications/a-65nm-compute-in-memory-7t-sram-macro-supporting-4-bit-multiply-and-accumulate-operation-by-employing-charge-sharing)

## 5. 一个能把三者串起来的复现实验

设下层是逻辑和供电入口，上层是 SRAM CIM 或模拟交叉阵列，散热边界放在上方。用一套明确标注为教学假设的参数。每次仿真保存材料、几何、激励、模型版本与结果，实验按下面顺序做。

| 步骤 | 变量与对照 | 输出与核验 |
|---|---|---|
| A. 跨层互连 | 驱动—分布式 RC 线—键合等效—负载。扫线长和负载，分别比较有无垂直段、保留和忽略耦合的情况 | 50% 延迟、上升时间、受害线串扰。把分段数加倍检查收敛 |
| B. 两层供电 | 两层电源/地网加封装 R/L 和各层去耦。输入同相与错相电流阶跃，扫键合点阻值、数量及去耦 | DC 最差压降、瞬态最低电压与时间、各垂直支路电流。DC 解和手算小网络对照，瞬态检查时间步长 |
| C. 双裸片热 | 固定各层总功率与冷却条件，比较上下热点对齐和错开。分别扫界面热阻、功耗脉宽和冷却边界 | 最高温度、两层温差、升温曲线。检查输入功率与稳态排热平衡，改变网格检查峰温稳定性 |
| D. CIM 误差 | 用 16×16 阵列起步。先算理想矩阵乘，依次加入线阻、有限建立时间、量化和噪声 | 位置相关误差、饱和率、均方误差和最坏输入。线阻趋近零且使用理想读出时回到理想结果 |
| E. 耦合与决策 | 将负载的功率图和电流波形传给 C、B，把温度和供电波形回填至时序与阵列模型。比较热点移位、增加供电点以及错峰开阵列 | 用相同任务比较峰温、最低 VDD、时序裕量、阵列误差、延迟与能量。记录模型有哪些依赖数据，做参数区间扫描 |

热与电路的时间尺度差很多。供电网络可以保留快速负载波形，温度可以在明确的时间窗内使用平均功率，同时保留能改变温升的负载阶段。延迟和误差模型可以用温度/供电查表。先完成单向传递，再根据敏感度决定是否迭代。练习的验收产物是一张方案对比表和一套可重跑输入，能够指出哪条物理路径决定了最后的取舍。

## 6. 公开文献与阅读任务

### 3D IC 与先进封装

1. **TSMC，SoIC 研究论文索引。** 先画 logic-on-logic 与 memory-on-logic 的堆叠结构，再找论文如何量化链路、热阻和键合性能。[台积电研究入口](https://research.tsmc.com/english/research/interconnect/publish-time-2.html)
2. **Next Generation TSMC-SoIC Platform，IEDM 2024。** 把键合工艺指标、链路和可靠性分开记，标注测试结构与样品边界。[论文入口](https://ieeexplore.ieee.org/abstract/document/10873473)
3. **Innovative SoIC Cool-Stacking Technology。** 追踪热阻累积在哪些层，阅读图表时记录功率分布、基准结构和冷却边界。[论文入口](https://xplorestaging.ieee.org/document/11038093)
4. **Wuu 等，AMD 3D V-Cache，ISSCC 2022。** 研究 64 MB 缓存裸片如何与 CPU 连接，分别追踪控制/数据流、物理互连和堆叠布局。[论文入口](https://ieeexplore.ieee.org/abstract/document/9731565) · [AMD 技术页面](https://www.amd.com/en/products/processors/technologies/3d-v-cache.html)
5. **TSMC 3Dblox、Ansys/TSMC 协同签核。** 自己列出哪些数据由堆叠描述交换，哪些由提取器、热工具、时序库和测试提供。[3Dblox](https://pr.tsmc.com/english/news/3070) · [多物理场签核](https://ansys.synopsys.com/en-gb/news-center/press-releases/9-25-24-ansys-tsmc-accelerate-3dic-with-ai)
6. **IEEE 1838。** 画出测试数据怎样从外部进入目标裸片，并说明裸片自身和跨裸片连接如何分别覆盖。[标准](https://standards.ieee.org/ieee/1838/5073/) · [工作组](https://grouper.ieee.org/groups/3Dtest/)
7. **HotSpot、3D-ICE 和 VoltSpot。** 从官方例子查输入的层栈、floorplan、功率轨迹和材料参数，分别复现热点与压降。[HotSpot](https://github.com/uvahotspot/HotSpot) · [3D-ICE](https://www.epfl.ch/labs/esl/research/open-source-tools-datasets/3d-ice/) · [VoltSpot 3D 示例说明](https://github.com/uvahotspot/VoltSpot/blob/master/HOWTO)

### 2nm GAAFET 与器件模型

8. **Loubet 等，Stacked nanosheet gate-all-around transistor，VLSI Technology 2017。** 起点论文。看剖面、片宽变化和器件曲线，理解 nanosheet 对缩放提供哪些自由度。[IBM 论文入口](https://research.ibm.com/publications/stacked-nanosheet-gate-all-around-transistor-to-enable-scaling-beyond-finfet)
9. **IBM 2nm 研究演示，2021。** 结合前一篇看内侧间隔层与寄生电容，以及研究测试结构的证据范围。[IBM Research](https://research.ibm.com/blog/2-nm-chip)
10. **Yeap 等，TSMC 2nm Platform Technology，IEDM 2024。** 看器件、MOL/BEOL、SRAM、逻辑测试芯片和 3D 集成组件怎样作为一个平台协同。[台积电论文条目](https://research.tsmc.com/page/transistor-structure/59.html)
11. **Sentaurus Device 与 Berkeley BSIM-CMG。** 对照器件偏置、几何和温度输出，与电路模型输入逐项连线。用同一偏置约定做一组简化 I–V 拟合和独立验证。[Sentaurus 文档](https://www.synopsys.com/content/dam/synopsys/silicon-engineering/documents/brochures/sentauras-tcad-brochure.pdf) · [BSIM-CMG 模型库](https://www.bsim.berkeley.edu/models/bsimcmg/)

### CIM 电路、芯片与跨层工具

12. **65nm 7T SRAM CIM，IBM 论文入口。** 跟随一次 4-bit 乘加的脉冲、电荷共享、列组合和 ADC 输出。写出各阶段的动态范围。[论文入口](https://research.ibm.com/publications/a-65nm-compute-in-memory-7t-sram-macro-supporting-4-bit-multiply-and-accumulate-operation-by-employing-charge-sharing)
13. **ISSCC 2024 Session 34。** 用会议原始导读找模拟、数字与混合架构案例，再回各论文核对数据位宽和指标边界。[会议导读 PDF](https://static1.squarespace.com/static/6130ef779c7a2574bd4b8888/t/683f410397a851776dcd8fe3/1748975883344/ISSCC2024PressKit.pdf)
14. **PICO-RAM。** 看局部电容怎样复用到输入、乘加和读出，以及论文怎样证明不同 PVT 条件下的表现。[作者预印本](https://arxiv.org/abs/2407.12829)
15. **IBM 64 核 PCM CIM，2023。** 看从单 tile 到多核推理的数字计算、互连和实测证据。[IBM 论文入口](https://research.ibm.com/publications/a-64-core-mixed-signal-in-memory-compute-chip-based-on-phase-change-memory-for-deep-neural-network-inference) · [公开预印本](https://arxiv.org/abs/2212.02872)
16. **IBM 模拟语音识别芯片，2023。** 对比阵列级与实际工作负载下的持续能效，追踪不同层之间如何交换激活和部分和。[IBM 论文入口](https://research.ibm.com/publications/an-analog-ai-chip-for-energy-efficient-speech-recognition-and-transcription)
17. **AIHWKit 与 Rapid yet accurate Tile-circuit and device modeling。** 分别开关 ADC 量化、器件噪声、IR drop，再看 IR drop 与输入/权重的相关性及其对校准的影响。[AIHWKit 论文](https://pubs.aip.org/aip/aml/article/1/4/041102/2923573/Using-the-IBM-analog-in-memory-hardware) · [阵列电路建模预印本](https://arxiv.org/abs/2506.00004)
18. **CrossSim 与 DNN+NeuroSim。** CrossSim 用于模拟交叉阵列非理想对数值精度的影响。NeuroSim 系列用于跨层性能、能量、面积等估算，具体指标和模型取决于版本与配置。给两套工具明确相同的位宽、阵列规模、外围电路和映射假设，再比较能够对应的结果。[CrossSim 源码与文档](https://github.com/sandialabs/cross-sim) · [NeuroSim 源码与版本](https://github.com/neurosim/NeuroSim) · [DNN+NeuroSim V2.0 论文预印本](https://arxiv.org/abs/2003.06471)

## 7. 学习顺序与验收

| 阶段 | 先读 | 应能独立交付 |
|---|---|---|
| 1. 堆叠与产品 | 1、4、5、6 | 画出裸片、信号、供电回流、散热和测试路径，解释选择堆叠的原因 |
| 2. 电气与热 | 2、3、7；做实验 A–C | 能复现跨层延迟、瞬态压降和热点曲线，解释各自由什么参数主导 |
| 3. 器件到电路 | 8–11 | 从 I–V/C–V 走到 SPICE 模型和反相器或环振，交代拟合与验证分别用了什么数据 |
| 4. CIM 到任务 | 12–18；做实验 D | 从一列波形走到阵列误差再到任务指标，能公平比较两篇论文的 TOPS/W |
| 5. 联合分析 | 做实验 E | 提交可重跑的多物理场对比，能说明哪个指标先超限、怎样修改设计，以及结论对哪些假设敏感 |

读每篇论文都写一页记录：要解决的问题、对照基准、模拟或实测对象、输入条件、关键图、自变量、指标分母、结果能迁移到哪一级。公开工具适合复现机理和设计趋势。商业 2nm 工艺和正式 3D 封装签核需要对应的代工模型卡、工艺与组装规则、温度及可靠性数据。本文的实验是设计与验证方案，未运行工具或生成实验结果。
