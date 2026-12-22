# EM-Skills

**面向电子显微镜与 Volume EM 的可复用 Agent Skills**

[English](README.md) | 简体中文

EM-Skills 将专业 EM 方法封装为按任务路由的 Agent Skills。每个 Skill 组合了领域知识、确定性脚本、模型与配置参考资料，以及科研质量门禁。

既可以只调用一个能力，例如审计元数据、比较 beta 或绘制已有标签；也可以组合多个 Skills 完成新数据集适配。Agent 应优先复用已有产物，只执行达到目标所需的阶段。

## Skills 总览

![EM-Skills 能力图：数据准备、重建、标注与审核、空间测量及可视化](docs/capabilities.svg)

| Skill | 适用任务 | 主要输出 |
| --- | --- | --- |
| [`discover-vem-datasets`](skills/discover-vem-datasets/SKILL.md) | 从 [awesome-vem-datasets](https://github.com/yanchaoz/awesome-vem-datasets) 检索并审计可用于具体任务的公开数据 | 带证据状态的候选清单、未决元数据、下游交接 manifest |
| [`register-serial-em`](skills/register-serial-em/SKILL.md) | SOFIMA、Popovych 的 metroEM/corgie（SEAMLeSS + ABCD）、FEABAS 连续切片配准 | 原生后端计划与日志、变换和连续性 QC、无损 TIFF、仅 XY 降采样 precomputed |
| [`segneuron-inference`](skills/segneuron-inference/SKILL.md) | SegNeuron affinity 推理与三维神经元重建 | affinity、多 beta instance、source-grid 标签、QC 图 |
| [`mitonet-inference`](skills/mitonet-inference/SKILL.md) | MitoNet/Empanada 线粒体分割 | semantic mask、三维 instance、profile 对比、QC 图 |
| [`suggest-em-annotations`](skills/suggest-em-annotations/SKILL.md) | 基于 embedding 的可变尺寸子体块选择 | 标注队列、UMAP/空间审核、获批清单 |
| [`bootstrap-em-segmentation`](skills/bootstrap-em-segmentation/SKILL.md) | 新 EM 数据上的跨 Skill 模型适配 | 粗分割、选择性修正、训练交接、配对评估 |
| [`review-em-segmentation`](skills/review-em-segmentation/SKILL.md) | 对已有 semantic 或 instance 标签进行独立完整性、指标与可视化审核 | 审核报告、校准对比图、可选人工审批记录 |
| [`cloudvolume-video`](skills/cloudvolume-video/SKILL.md) | Neuroglancer 数据准备、局部 overlay、密度图、平滑镜头与三维 mesh 展示 | 验证后 precomputed、viewer 交接、MP4、PLY mesh |
| [`blender-em-cutaway`](skills/blender-em-cutaway/SKILL.md) | 原始 EM 体数据与轮廓 mesh 的同坐标 Blender 可视化、保守阶梯裁剪 | 原生网格 VDB、可编辑场景、分层渲染、几何审计、校验后 PNG |
| [`em-annotation-workbench`](skills/em-annotation-workbench/SKILL.md) | 分发独立离线阅片包，收集逐视野判断、点与多边形 | 本地 HTML、私有映射、已核对的答卷 |
| [`em-organelle-spatial-analysis`](skills/em-organelle-spatial-analysis/SKILL.md) | 测量二维或三维掩膜的邻近关系、占比与轴向梯度 | 逐实例表、明确分母的多阈值统计、分箱结果 |
| [`em-scientific-film`](skills/em-scientific-film/SKILL.md) | 用已核验的图像、短片与授权音轨制作科研影片 | 分镜、时间轴、MP4、可选 SRT、解码检查 |

输入可包括 TIFF、NumPy、Zarr、N5、CloudVolume/precomputed，以及 FIB-SEM、SBF-SEM、ATUM-SEM、ssTEM 等连续切片或体电镜数据。

## Skills 如何联动

已审核的候选框可导出指定二维切面，交由 `$em-annotation-workbench` 分发和回收，再由 `$review-em-segmentation` 汇总双人一致性和待仲裁项。空间定量直接使用已配准的掩膜；同一视野的原图、分割擦除对比和同倍率三维图可以作为 `$em-scientific-film` 的素材。三条路径可以单独使用。

未配准的连续切片先交给 `$register-serial-em`，再做下游分析。它保留独立体数据边界，使用固定版本的官方后端，验证原始采样网格的 TIFF 与仅 XY 降采样 precomputed。已有合格配准结果可直接导出，无需重跑配准。

数据选择请求先交给 `$discover-vem-datasets`，由它生成候选清单并向执行型 Skill 导出交接 manifest。单阶段分析请求直接交给对应 Skill；当请求跨越粗分割、选择性修正和模型适配时，由 `$bootstrap-em-segmentation` 协调。

```text
科研数据需求
  → $discover-vem-datasets：候选清单、来源审计、交接 manifest
  → 选定的未见 3D EM（xy: 5–10 nm）
  → $segneuron-inference：零样本粗分割
  → $suggest-em-annotations：可变尺寸区域选择
  → 人工专家：连通性修正
  → SegNeuron 微调或轻量模型训练
  → $segneuron-inference：配对 holdout 评估
  ↺ 仅从训练区域选择新样本并继续迭代
```

**5–10 nm xy 是适用性检查范围，不是性能保证。** 通用 checkpoint 可能在未见数据上产生较好的粗分割，但只有通过代表性 Pilot 和独立 holdout 评估后，才能声称达到突出性能。

选择性标注由 `$suggest-em-annotations` 完成：它在固定预算下选择可变尺寸区域。专家查看 raw/coarse overlay，并在获批子体块内修正连通性。只有存在真实、固定版本的训练适配器时才执行训练。

已有分割产物可交给 `$review-em-segmentation`，独立检查完整性、生成 source-aligned 对比图、报告描述性 QC，并在存在冻结 ground truth 时计算指标。自动评分永远不会授予科研审批；任何决定都由具名人工审核者另行记录。

当分割产物与物理网格固定后，可调用 `$cloudvolume-video` 准备并验证派生的 Neuroglancer precomputed 图层，再展示选定局部视野或 mesh 场景；它不会修改上游标签或模型决策。

如果需要原始 EM 体数据与已有轮廓的静态整体图，可使用 `$blender-em-cutaway` 在同一物理坐标系中构建 Blender 场景。它先区分裁剪、数据缺失和显示问题，再进行局部修订，并锁定已确认的相机、轮廓及灰度设置。

## 快速开始

### 安装

让 Codex 安装一个或多个完整 Skill 目录：

```text
请从 yanchaoz/EM-Skills 安装 skills/discover-vem-datasets。
请从 yanchaoz/EM-Skills 安装 skills/register-serial-em。
请从 yanchaoz/EM-Skills 安装 skills/segneuron-inference。
请从 yanchaoz/EM-Skills 安装 skills/mitonet-inference。
请从 yanchaoz/EM-Skills 安装 skills/suggest-em-annotations。
请从 yanchaoz/EM-Skills 安装 skills/bootstrap-em-segmentation。
请从 yanchaoz/EM-Skills 安装 skills/review-em-segmentation。
请从 yanchaoz/EM-Skills 安装 skills/cloudvolume-video。
请从 yanchaoz/EM-Skills 安装 skills/blender-em-cutaway。
安装此仓库中的 skills/em-annotation-workbench、skills/em-organelle-spatial-analysis 和 skills/em-scientific-film。
```

请安装整个目录，而不是只复制 `SKILL.md`。安装后新建 Codex 任务，使 Skills 被重新发现。

### 提供必要信息

处理新数据时，请尽量提供：

- 数据路径或 URI 与格式；
- 轴顺序，例如 `zyx`；
- 以 nm 表示的真实 voxel size；
- 任务目标与输出位置；
- 执行所需 checkpoint、环境或后端；
- 必须隔离的 validation/test/holdout 范围。

关键科研元数据缺失或互相矛盾时，Skill 会报告问题，不会自行猜测。

## 调用示例

### 1. 数据集发现与下游交接

```text
请用 $discover-vem-datasets 查找 xy 不超过 10 nm、具有 neuron instance
标签的开放鼠脑皮层 Volume EM 数据。区分上游表格报告的元数据与已在权威来源
核验的字段，比较生物学与运行条件的匹配度，并将最佳候选导出为
$segneuron-inference 交接 manifest。现在不要下载数据。
```

### 2. 神经元重建与 beta 审核

```text
请对这份 50 × 4 × 4 nm、zyx Volume EM 使用 $segneuron-inference。
先运行代表性 Pilot，生成 affinity，并在相同物理位置比较
beta = [0.10, 0.25, 0.50, 0.75]。展示 raw EM、affinity、membrane
和 instance overlay；等我选择 beta 后再生成最终结果。
```

如果只需要一个阶段：

```text
请用 $segneuron-inference 比较这些已有 beta 候选并绘制 overlay，
不要重新运行推理。
```

### 3. 线粒体分割

```text
请对这份 zyx EM volume 使用 $mitonet-inference。审计 voxel size，
运行 Pilot，比较命名的 8 nm 与 16 nm profiles，并绘制 raw、foreground、
instance overlay 和 XZ 连续性图。等我选择 profile 后再继续。
```

### 4. 选择性标注

```text
请用 $suggest-em-annotations 在 24,000,000 voxel 预算下，从这份数据中
选择可变尺寸的神经元标注区域。使用固定的 EMFoundation BASE encoder，
排除 holdout，绘制 UMAP、空间位置和 raw review 图；等我逐个接受或拒绝后，
再导出最终标注队列。
```

### 5. 未见数据集适配

```text
请对这份未见过的 30 × 8 × 8 nm、zyx EM 数据使用
$bootstrap-em-segmentation。先生成 SegNeuron zero-shot 粗分割，再用
$suggest-em-annotations 选择可变尺寸修正区域；为专家准备 raw/coarse overlay，
导出经过验证的训练交接，并在冻结 holdout 上比较适配后的 checkpoint。
```

### 6. 独立分割审核

```text
请用 $review-em-segmentation 将这些已有 source-grid instance 标签与冻结的专家
holdout 对比。验证轴顺序、分辨率、物理对齐和标签语义，报告 foreground 与
instance 指标，生成带物理标尺的 overlay；在我审核证据前保持科研审批 withheld。
```

没有 ground truth 时，Skill 只并列报告描述性 QC，不对候选准确率排序。

### 7. Neuroglancer 准备与 CloudVolume 展示

```text
请对这些肾脏数据使用 $cloudvolume-video。如果输入是 TIFF、NPY、Zarr 或 N5，
先按明确的轴顺序和 voxel size 生成派生的 Neuroglancer precomputed 数据，
做精确回读验证并生成 viewer 交接；已有 precomputed 输入则跳过转换。然后审计物理对齐，
使用有界的 1 x 1 mm context ROI，在完全相同的坐标上展示分割结果，随后将每一类
密度图分别以完整大视野逐张展示。全局结果与局部审阅停留镜头必须完全静止。
记录随机种子，从该 context 内随机选择四个组织有效的 200 x 112.5 um 局部视野；
只在视野切换期间移动镜头，到达四个位置后静止展示组合 overlay。不要把随机位置擅自命名为
解剖区域，也不要在每个局部位置重复全部 context 阶段。让 raw 与 mask 始终共用一个物理变换。
如果存在有效的三维 mesh
元数据，导出指定 segment IDs，并生成经过验证的 turntable 视频。
```

### 8. 原始 EM 体数据的 Blender 阶梯剖切图

```text
使用 $blender-em-cutaway 根据原始 EM 体数据和 OBJ 轮廓制作两级阶梯剖切图。
先验证轴、单位、零值语义和 Z 方向，保留外围组织、真实物理尺度与完整轮廓。
疑似缺口先对照原始切片；连续切面要来自同一原生平面，不能用邻层纹理补条。
后续局部修订保持已确认的相机、灰度和其他区域不变，并提供几何与像素差异审核。
```

该 Skill 提供[项目决策与证据记录](skills/blender-em-cutaway/references/case-study.zh-CN.md)及可生成的合成测试数据；公开包不包含私有 EM、mesh、凭据或运行环境。

### 9. 连续切片配准

```text
请用 $register-serial-em 在同一代表性小范围比较 SOFIMA、Popovych 的 Nature
Communications metroEM/corgie 流程和 FEABAS。四个目录是独立体数据，各100层，
XYZ分辨率为5,5,100 nm。保留原始强度与移动后的边界；缺少模型时如实报告。
把认可的结果导出为无损 TIFF 和仅 XY 降采样的 CloudVolume，检查前后对比和 XZ/YZ 连续性。
```

### 10. 离线标注、空间测量与剪辑（独立示例）

- 用 `$em-annotation-workbench` 将获批视野做成双人离线标注包。管理员映射单独保存，不要发送。
- 用 `$em-organelle-spatial-analysis` 对比不同阈值下的邻近实例占比和边界占比，列出被排除的对象数和有效组织面积。
- 用 `$em-scientific-film` 把已核验的静帧与短片排成分镜并输出字幕时间轴，先不渲染。

## Skill 运行时保留什么

| 关注点 | 处理方式 |
| --- | --- |
| 物理尺度 | 记录轴、voxel size、offset、bounds 与 source/model/delivery grids |
| 可复现性 | 固定数据、代码、checkpoint、配置、命令与输出身份 |
| 昂贵计算 | 先审计、规划、Pilot 和 dry-run job，再扩大规模 |
| 人工决策 | 记录 beta/profile 选择和标注 accept/reject |
| 科研结论 | 区分完整性/QC 与准确率；性能结论必须有 holdout 证据 |
| 失败处理 | 元数据、数据泄漏、网格、模型或产物异常时停止并报告 |

完整字段、参数和命令位于各 Skill 的 `references/` 与 `scripts/` 中。

## 真实结果示例

以下示例用于展示执行和 QC 链路，不能替代 ground-truth benchmark。

### SegNeuron：`syn178/raw[:18, :256, :256]`

- 记录的 source/model grids：`50 × 4 × 4 nm → 50 × 8 × 8 nm`；
- 生成三通道 affinity；
- 在记录的 `beta = 0.25` 下得到 35 个非背景 instance；
- 仅包含 18 个 z slices，且没有神经元 instance ground truth。

| 四面板汇总 | Beta 对比 |
| --- | --- |
| ![syn178 SegNeuron summary](examples/syn178-pilot/segneuron-summary.png) | ![syn178 beta sweep](examples/syn178-pilot/beta-sweep.png) |

[SegNeuron Pilot 记录](examples/syn178-pilot/README.md)

### MitoNet：`syn178/raw[:18, :256, :256]`

8 nm 与 16 nm MitoNet-mini profiles 检测到同一个线粒体候选，二值 mask Dice 为 `0.8710`。这是没有线粒体 ground truth 的 profile/QC 对比。

| 8 nm profile | 16 nm profile |
| --- | --- |
| ![MitoNet 8 nm QC](examples/syn178-mitonet-pilot/qc-scale-8nm.png) | ![MitoNet 16 nm QC](examples/syn178-mitonet-pilot/qc-scale-16nm.png) |

[MitoNet Pilot 记录](examples/syn178-mitonet-pilot/README.md)

### 标注建议：AC3/AC4 `0.tif`

- 输入：`256 × 1024 × 1024`、`uint8`、zyx；
- embedding：EMFoundation BASE encoder 生成的 `3375 × 512` 特征；
- candidates：四种尺寸共 8,410 个候选框；
- 选择：六个框，使用 22,806,528 / 24,000,000 预算 voxel；
- embedding coverage：49.63%，`k = 30`。

| 选择结果 | Raw 子体块审核 |
| --- | --- |
| ![AC3AC4 annotation selection](examples/ac3ac4-annotation-advisor/selection-overview.png) | ![AC3AC4 raw review gallery](examples/ac3ac4-annotation-advisor/raw-subvolume-gallery.png) |

该队列仍是需要人工审核的 draft；embedding coverage 本身不能证明下游分割得到提升。[完整标注建议记录](examples/ac3ac4-annotation-advisor/README.md)

### CloudVolume 视频：肾脏局部视野

视频在一个有界的 **1 x 1 mm** context ROI 上展示分割结果，并把四类密度图以完整大视野逐张展示；随后可见地移动到该 ROI 内四个由固定种子生成的 **200 x 112.5 um** 随机局部视野。全局与局部结果停留镜头完全锁定，运动只发生在视野切换期间。随机位置使用中性编号，不推断解剖身份。密度表示预测结构在有效组织像素中的占比，不能替代 ground-truth 准确率评估。

| 视频关键帧验证 | 固定种子的随机局部占比汇总 |
| --- | --- |
| ![肾脏视频 mask、overlay 与密度关键帧](examples/kidney-local-cloudvolume-video/kidney-local-fields-tour-contact-sheet.jpg) | ![肾脏局部密度对比](examples/kidney-local-cloudvolume-video/local-region-density-comparison.png) |

[▶ 查看或下载经过验证的 38 秒、1080p 肾脏 context-to-random-local 视频](examples/kidney-local-cloudvolume-video/kidney-local-fields-tour.mp4)

该肾脏来源是单切片 WSI，因此不会被包装成真实三维 mesh 结果。Skill 测试会独立验证已有 mesh 读取、有界标签转 mesh、完整 PLY 导出、无界面 turntable 渲染与视频校验。[完整局部视野记录](examples/kidney-local-cloudvolume-video/README.md)

## 科研质量门禁

- 根据真实 voxel size 选择模型网格，不只依据数组尺寸。
- 全体积昂贵计算前先运行代表性 Pilot。
- 将预测、后处理、标签恢复和科研审批分别检查。
- 不把 affinity、semantic mask 或建议框称为最终 instance label。
- selection 与 training 必须排除 validation/test/holdout。
- 对拓扑敏感参数和专家修正保留人工决策记录。
- 区分“运行成功”“QC 合理”和“准确率得到验证”。

## 仓库结构

```text
EM-Skills/
├── skills/
│   ├── discover-vem-datasets/
│   ├── register-serial-em/
│   ├── segneuron-inference/
│   ├── mitonet-inference/
│   ├── suggest-em-annotations/
│   ├── bootstrap-em-segmentation/
│   ├── review-em-segmentation/
│   ├── em-annotation-workbench/
│   ├── em-organelle-spatial-analysis/
│   ├── em-scientific-film/
│   ├── cloudvolume-video/
│   └── blender-em-cutaway/
├── docs/
├── examples/
├── README.md
└── README.zh-CN.md
```

每个 Skill 都包含凝练的 `SKILL.md`、`agents/` 中的界面元数据，以及按需提供的 `scripts/`、`references/` 和 `evals/`。

## 技术文档

- [标注与回收](skills/em-annotation-workbench/references/protocol.md)
- [测量定义](skills/em-organelle-spatial-analysis/references/measurement.md)
- [影片剪辑](skills/em-scientific-film/references/edit.md)

- 连续切片配准：[Skill](skills/register-serial-em/SKILL.md) · [后端选择](skills/register-serial-em/references/backends.md) · [输入与结果契约](skills/register-serial-em/references/project-contract.md) · [QC](skills/register-serial-em/references/quality.md) · [验证范围](skills/register-serial-em/references/validation.md)
- 数据发现：[Skill](skills/discover-vem-datasets/SKILL.md) · [目录 schema](skills/discover-vem-datasets/references/catalog-schema.md) · [筛选与交接](skills/discover-vem-datasets/references/selection-and-handoff.md) · [目录快照](skills/discover-vem-datasets/references/datasets.json)
- SegNeuron：[Skill](skills/segneuron-inference/SKILL.md) · [配置](skills/segneuron-inference/references/config-schema.md) · [分辨率与网格](skills/segneuron-inference/references/resolution-and-grids.md) · [部署](skills/segneuron-inference/references/deployment.md)
- MitoNet：[Skill](skills/mitonet-inference/SKILL.md) · [模型契约](skills/mitonet-inference/references/model-contract.md) · [配置](skills/mitonet-inference/references/config-schema.md)
- 标注建议：[Skill](skills/suggest-em-annotations/SKILL.md) · [EMFoundation 适配器](skills/suggest-em-annotations/references/emfoundation-adapter.md) · [评估方案](skills/suggest-em-annotations/references/evaluation-protocol.md)
- 自适应重建：[Skill](skills/bootstrap-em-segmentation/SKILL.md) · [跨 Skill 组合契约](skills/bootstrap-em-segmentation/references/composition-contract.md)
- 分割审核：[Skill](skills/review-em-segmentation/SKILL.md) · [产物契约](skills/review-em-segmentation/references/artifact-contract.md) · [配置](skills/review-em-segmentation/references/config-schema.md) · [质量门禁](skills/review-em-segmentation/references/quality-gates.md)
- CloudVolume 视频：[Skill](skills/cloudvolume-video/SKILL.md) · [配置](skills/cloudvolume-video/references/config-schema.md) · [precomputed 契约](skills/cloudvolume-video/references/precomputed-contract.md) · [mesh 契约](skills/cloudvolume-video/references/mesh-contract.md) · [质量门禁](skills/cloudvolume-video/references/quality-gates.md)

- Blender EM 剖切：[Skill](skills/blender-em-cutaway/SKILL.md) · [配置](skills/blender-em-cutaway/references/configuration.md) · [运行](skills/blender-em-cutaway/references/operations.md) · [故障分诊](skills/blender-em-cutaway/references/troubleshooting.md) · [项目记录](skills/blender-em-cutaway/references/case-study.zh-CN.md)

## License

使用与再分发条款请参见仓库 License。

