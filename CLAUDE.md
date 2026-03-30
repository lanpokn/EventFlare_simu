# EventMamba-FX Two-Step Event Generator Memory

## 🆕 图片序列炫光叠加工具 **[2026-03-30 新增需求]**

### 📋 `add_flare_to_sequence.py` - 视频/图片序列炫光叠加工具
**功能**: 对已有图片序列（如NeRF渲染输出）叠加光源和炫光效果，生成成对的干净/污染场景序列。

**核心设计原则**:
- ✅ **位置感知**: 读取原始图片，检测其中偏白色的圆形区域，以此作为光源中心位置（不再随机）
- ✅ **参数可控**: 频闪强度、频率、炫光图片、反射炫光参数等均可CLI指定（默认开启频闪）
- ✅ **解耦输出**: 生成两个同级文件夹，分别为 `_light`（光源）和 `_flare`（光源+炫光）
- ✅ **固定变形**: 变形参数固定（scale, no rotation/shear），只做平移对齐到检测位置

**测试数据集**: `E:\BaiduSyncdisk\2025\event_flick_flare\experiments\3D_reconstruction\datasets_new\lego3_normal\train\`
- 200张PNG图片（480×640，含alpha通道）
- 光源白圆区域: x≈319, y≈0-79（中心约(319,40)，顶部边缘处）
- 输出到: `train_light\` 和 `train_flare\`（同级目录）

**默认炫光图片**: `E:\2025\physical_deflare\Datasets\Flare7Kpp\Flare7Kpp\Flare-R\Compound_Flare\000000.png`
- Linux路径: `/mnt/e/2025/physical_deflare/Datasets/Flare7Kpp/Flare7Kpp/Flare-R/Compound_Flare/000000.png`
- 对应光源图片: `/mnt/e/2025/physical_deflare/Datasets/Flare7Kpp/Flare7Kpp/Flare-R/Light_Source/000000.png`
- 炫光图片尺寸: 756×1008, 光源中心在(513, 380)

**关键CLI参数**:
```bash
python add_flare_to_sequence.py \
  --input_dir /path/to/train \
  --flare_image /path/to/000000.png \   # 散射炫光图片
  --scale 1.0 \                          # 缩放比例（默认1.0）
  --frequency 5.0 \                      # 频闪频率Hz（默认5.0，慢速可见频闪）
  --flicker_baseline 0.4 \              # 最低强度（默认0.4）
  --flicker_amplitude 0.6 \             # 频闪幅度（默认0.6，即强度在0.4-1.0间）
  --fps 30 \                             # 序列帧率（用于计算频闪曲线，默认30）
  --reflection / --no_reflection \      # 是否叠加GLSL反射炫光（默认开启）
  --reflection_size 0.2 \               # 反射炫光大小（默认0.2）
  --brightness_threshold 240 \          # 光源检测亮度阈值（默认240）
  --gamma 2.2                           # Gamma值（默认2.2，用于ACES混合）
```

**炫光叠加方式 - ACES gamma-correct混合**:
叠加方式参考真实ISP pipeline，使用ACES色调映射（非简单RGB相加）：
1. Gamma展开至线性空间: `x^gamma`
2. ACES逆变换至HDR线性空间（解除色调压缩）
3. 在HDR线性空间中相加（物理正确：光子相加）
4. ACES正向色调映射（优雅处理饱和，避免截断）
5. Gamma压缩回sRGB: `x^(1/gamma)`
- **背景保真保证**: 当炫光=0时背景完全不变（ACES逆+正恒等变换）
- **最大暗化量 ≤ 1/255**（量化误差），无"黑洞"效应

**光源位置检测算法**:
1. 计算每帧的亮度图（ITU-R BT.709）
2. 阈值过滤（默认>200）找出亮白色区域
3. 计算连通区域重心作为光源中心
4. 若检测失败，使用第一帧的检测结果或图像中心

**炫光叠加逻辑**:
1. 加载炫光图片，找到其内部的光源中心（最亮点）
2. 根据scale缩放炫光图片
3. 平移使炫光内光源中心 = 检测到的外部光源位置
4. 根据频闪曲线乘以强度系数
5. 加性叠加（Screen模式可选）到背景上

**输出**:
- `{input_dir}_light/`: 背景 + 光源图片叠加
- `{input_dir}_flare/`: 背景 + 光源 + 散射炫光 + 反射炫光叠加

### ✅ 完成状态 **[2026-03-30 完成]**
- [x] `add_flare_to_sequence.py` 创建
- [x] 光源位置检测验证（lego3_normal数据集）— 使用连通域分析，选最大+最圆+最均匀的亮斑，默认threshold=240
- [x] 炫光叠加效果验证 — light: ~514-1418px新增，flare: ~22908-45563px新增
- [x] 频闪效果验证 — 三角波, 5Hz默认, 0.4基线+0.6幅度
- [x] GLSL反射炫光集成测试 — GPU加速，640×480分辨率，固定time_seed=12.5确保稳定形状
- [x] ACES gamma-correct混合 — 背景零暗化（≤1/255），ACES逆+正变换确保保真

**注意事项**:
- 默认brightness_threshold=240（不是200），可避免将场景亮白表面误认为光源
- 光源检测评分：`score = size * aspect * uniformity`，自动选择正确的圆形光源标记
- 炫光图片内部的光源中心通过同样的亮度分析自动检测
- scale=0.3为lego3_normal数据集的合适默认值，其他场景可能需要调整

## 🎯 项目核心定位
EventMamba-FX Two-Step Event Generator是一个**解耦的事件数据生成系统**，采用两步独立流程生成炫光事件和合成事件数据。

**🚀 重要：这是全新的two-step架构，完全解耦炫光生成和事件合成，输出标准DVS格式H5文件，移除了所有特征提取和标签生成。**

## Environment Setup 🔧 CRITICAL
- **MUST USE**: `source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare`
- 环境包含必需依赖：PyTorch, NumPy, H5py, OpenCV, YAML, tqdm等
- Python 3.10.18，推荐GPU环境（GLSL反射炫光生成需要CUDA加速）

## 🚀 系统状态：两步解耦架构 + 散射反射炫光融合 + 同步光源事件 + 三元智能合成 ✅ 完成

### ✅ 核心架构特性
- **Step 1**: ✅ 散射+反射炫光融合生成器 + 同步光源事件生成器 **[已完成]**
  - `output/data/flare_events/*.h5` - 散射炫光 + GLSL反射炫光融合 ✅
  - `output/data/light_source_events/*.h5` - 纯光源事件（无反射） ✅
  - **完美像素级时间戳级对齐**: 使用共享"剧本"确保同步 ✅
  - **测试验证通过**: 图片配对、参数同步、视频帧对齐全部成功 ✅
- **Step 2**: ✅ 三元智能事件合成器 **[重构完成]**
  - **输入**: 背景事件(DSEC随机) + 炫光事件(Step1) + 光源事件(Step1)
  - **🆕时间处理**: 炫光+光源事件归一化后添加0-5ms随机偏移(模拟光源突然打开)
  - **输出1**: `background_with_light_events/*.h5` - 背景+光源事件
  - **输出2**: `full_scene_events/*.h5` - 背景+光源+炫光完整场景
  - **文件匹配**: 智能前缀匹配，支持 `flare_xxx.h5` ↔ `light_source_xxx.h5` 配对
  - **Debug可视化**: 支持5种事件类型独立可视化
- **标准DVS格式**: `/events/t, /events/x, /events/y, /events/p`
- **无特征提取**: 输出原始事件数据，无任何后处理
- **无标签生成**: 移除复杂的逐事件标签，专注纯事件数据
- **完全解耦**: 两步可独立运行，便于调试和修改

### 📊 新输出格式 (标准DVS H5格式)
```bash
# Step 1 输出：同步的炫光事件 + 光源事件对
output/data/flare_events/flare_sequence_xxx.h5          # 散射+反射融合炫光事件
├── /events/t  [N] int64    # 时间戳 (微秒)
├── /events/x  [N] uint16   # X坐标
├── /events/y  [N] uint16   # Y坐标  
└── /events/p  [N] int8     # 极性 (1/-1)

output/data/light_source_events/light_source_sequence_xxx.h5  # 🆕 纯光源事件（同名同步）
├── /events/t  [N] int64    # 时间戳 (微秒) - 与炫光事件完美同步
├── /events/x  [N] uint16   # X坐标 - 与炫光事件完美对齐
├── /events/y  [N] uint16   # Y坐标 - 与炫光事件完美对齐
└── /events/p  [N] int8     # 极性 (1/-1)

# Step 2 输出：双阶段独立合成事件
output/data/background_with_light_events/composed_sequence_xxx_bg_light.h5  # 背景+光源事件 (干净场景)
output/data/background_with_flare_events/composed_sequence_xxx_bg_flare.h5  # 背景+炫光事件 (污染场景)
# 同样的 /events/* 格式
```

### 🎮 新使用方式
```bash
# 完整流程 - 生成同步的炫光/光源事件对 + 事件合成
python main.py --debug

# 分步执行  
python main.py --step 1 --debug  # 🆕 生成同步的炫光+光源事件对
python main.py --step 2 --debug  # 合成事件 (需要Step1先完成)

# 测试系统
python test_new_system.py
```

## 🏗️ 新架构组件

### 主要文件结构
```
EventMamba-FX-Two-Step-Generator/
├── main.py                          # 两步流程主入口 🆕
├── test_new_system.py               # 系统测试脚本 🆕
├── configs/
│   └── config.yaml                  # 两步模式配置 ✅ 更新
├── src/                             # 核心组件
│   ├── flare_event_generator.py     # Step1: 独立炫光生成器 🆕
│   ├── event_composer.py            # Step2: 事件合成器 ✅ 重构完成
│   ├── flare_synthesis.py           # 炫光图像合成 ✅
│   ├── dvs_flare_integration.py     # DVS仿真器集成 ✅
│   ├── dsec_efficient.py            # DSEC背景加载 ✅
│   ├── event_visualization_utils.py # Debug可视化 ✅
│   └── [legacy files]               # 旧文件保留，不再使用
├── simulator/
│   └── DVS-Voltmeter-main/          # DVS物理仿真器 ✅
├── R_flare_generator/               # 反射炫光生成器 ✅
│   ├── GLSL_flare_ultra_fast_gpu.py # 主要：极致优化GPU反射炫光生成器
│   ├── test_light_continuity_center.py # 连续性测试脚本
│   ├── generate_UE.py               # UE5方案 (一般不用)
│   └── test_UE.py                   # UE5测试 (一般不用)
├── data/
│   └── bg_events/                   # DSEC背景事件(输入) ✅
└── output/
    ├── data/                        # 新输出结构 ✅ 更新
    │   ├── flare_events/            # Step1: 散射+反射炫光事件
    │   ├── light_source_events/     # Step1: 纯光源事件
    │   ├── background_with_light_events/ # Step2: 背景+光源事件
    │   └── full_scene_events/       # Step2: 完整场景事件
    └── debug/                       # Debug可视化 🆕
        ├── flare_generation/        # Step1 debug
        └── event_composition/       # Step2 debug
```

### 🆕 同步光源事件生成数据流程 ("剧本"式架构)
```mermaid
graph TD
    subgraph "Step 1: 同步炫光+光源事件生成"
        A[Flare7K图片配对] --> B[炫光图片+光源图片]
        B --> C[🎬 生成共享"剧本"]
        C --> D[频闪曲线+运动路径+变换参数+反射参数]
        
        D --> E[炫光视频渲染]
        D --> F[光源视频渲染]
        B --> E
        B --> F
        
        E --> G[散射+反射融合]
        F --> H[纯光源序列]
        
        G --> I[DVS仿真-炫光]
        H --> J[DVS仿真-光源]
        
        I --> K[flare_events/*.h5]
        J --> L[🆕 light_source_events/*.h5]
    end
    
    subgraph "Step 2: 事件合成"
        M[DSEC背景事件] --> O[事件合成器]
        K --> O
        O --> P[bg_events/*.h5]
        O --> Q[merge_events/*.h5]
    end
    
    subgraph "Debug可视化"
        K --> R[炫光事件Debug]
        L --> S[🆕 光源事件Debug]
        P --> T[Step2 Debug]
        Q --> T
    end
```

## 🚀 使用指南

### 快速开始 (推荐)
```bash
# 激活环境
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# ✅ 完整两步流程 (训练/验证模式)
python main.py --debug

# ✅ 分步执行
python main.py --step 1 --debug    # 只生成炫光事件
python main.py --step 2 --debug    # 只合成事件

# 🧪 测试模式 (生成测试集，模拟路灯炫光)
python main.py --test                        # 生成测试集 (默认10个序列)
python main.py --test --debug                # 测试集 + Debug可视化
python main.py --test --num-sequences 50     # 🆕 自定义生成50个序列
python main.py --test --step 2 --num-sequences 5  # 只运行Step2，生成5个序列

# 🆕 测试模式输出三元数据（描述性文件名）
# 文件名格式: composed_XXXXX_{flare_name}_{dsec_file}_t{start}-{end}_{type}.h5
# output/test/background_only_events/      纯背景事件 (无光源无炫光)
# output/test/background_with_light_events/  背景+光源事件 (干净场景)
# output/test/background_with_flare_events/  背景+炫光事件 (污染场景)

# ✅ 系统测试 (可选)
python test_new_system.py
```

### 🎯 测试模式特殊配置 (路灯模拟)

**测试模式与训练模式的关键区别**:

| 参数 | 训练/验证模式 | 测试模式 (路灯) |
|------|--------------|----------------|
| **炫光源图像** | Compound_Flare | Glare_with_shimmer |
| **炫光位置** | 全画面随机 | 仅上1/3部分 (y < 200px@760×600) |
| **位置随机范围** | 保守（确保轨迹在画面内） | **✅ 放宽**（x: [0,760], y: [0,200]） |
| **平移范围** | ±20% | ±6.7%水平, 0%垂直 |
| **运动范围** | 最大180像素 | 最大60像素 (1/3缩小) |
| **缩放范围** | 0.8-1.5× | 0.6-1.0× |
| **垂直翻转** | 30%概率 | ❌ 禁用 |
| **频闪启用** | 70%概率 | ✅ 100%启用 |
| **序列数量** | 2000训练+50验证 | 10个测试序列 |
| **随机种子** | 随机 | 固定seed=42 |
| **合成方法** | 可配置 | physics_noRandom_noTen |
| **输出目录** | `output/data/` | `output/test/` |
| **🆕纯背景输出** | ❌ 不生成 | ✅ 生成background_only |
| **🆕编号继续** | ✅ 支持 | ✅ 支持 |
| **🆕描述性文件名** | ❌ 简单序号 | ✅ 包含源图片和背景来源 |

**实现原理**:
- **炫光源图像**: 测试模式使用 `Flare7K/Scattering_Flare/Glare_with_shimmer/` (眩光+闪烁效果，1440×1440分辨率)
- **缩放调整**: 测试模式0.6-1.0×（整体偏小），训练模式0.8-1.5×
- **🔧 RandomAffine平移**: 测试模式水平±6.7%，**垂直=0**（禁用垂直平移）
- **🔧 关键修复-向上偏移**: 测试模式强制向上偏移200像素，抵消Flare7K图像中心位置(720, 720)
- **🔧 位置随机范围放宽** **[2025-10-30]**: 测试模式不再减去dy_total，起始位置全范围随机（x: [0,760], y: [0,200]），允许运动后超出，提供充分的位置多样性
- **运动距离缩小**: 最大60像素移动（训练模式180像素），模拟路灯的小幅抖动
- **边界策略**: 测试模式margin=0（允许炫光部分露出画面），训练模式margin=50（完全在画面内）
- **禁用垂直翻转**: 确保炫光始终保持在上方
- **频闪强制启用**: 测试模式100%启用频闪（训练模式70%概率），模拟路灯闪烁特性
- **编号自动继续**: 检测现有文件数量，从下一个编号开始生成（不覆盖已有数据）
- **统一CenterCrop**: 测试和训练模式都使用中心裁剪
- **🆕 描述性文件名** **[2025-10-30]**: Test模式文件名包含炫光源图片名、DSEC文件名、时间窗口，便于论文制图溯源

**适用场景**: 模拟车载摄像头拍摄路灯场景，炫光通常出现在画面上部

### 🆕 测试模式三元数据输出 **[2025-10-30 新增]**

测试模式下，Step 2会自动生成三种配对数据，用于完整的炫光去除实验：

```bash
output/test/
├── background_only_events/           # 纯背景事件 (Ground Truth参考)
│   └── composed_XXXXX_bg_only.h5
├── background_with_light_events/     # 背景+光源事件 (干净场景，去炫光目标)
│   └── composed_XXXXX_bg_light.h5
└── background_with_flare_events/     # 背景+炫光事件 (污染场景，去炫光输入)
    └── composed_XXXXX_bg_flare.h5
```

**三元数据用途**:
- **background_only**: 纯背景事件，不包含任何光源或炫光，可作为参考基准
- **background_with_light**: 干净场景（背景+光源），炫光去除的目标输出
- **background_with_flare**: 污染场景（背景+炫光），炫光去除的输入
- **完整对比**: 支持多级对比实验（无光源 vs 有光源 vs 有炫光）

**文件命名** **[2025-10-30 增强]**:
- 所有文件使用相同的序号 `XXXXX`，确保三者完全对应
- 使用相同的背景事件数据，保证公平对比
- **🆕 描述性文件名**: Test模式文件名包含完整溯源信息
  - 格式: `composed_XXXXX_{flare_name}_{dsec_file}_t{start}-{end}_{type}.h5`
  - 示例: `composed_00000_123_zurich_city_00_a_t5234-5334_bg_light.h5`
  - `{flare_name}`: Flare7K源图片名称（无扩展名）
  - `{dsec_file}`: DSEC背景事件H5文件名（无扩展名）
  - `t{start}-{end}`: 背景事件时间窗口（毫秒）
  - `{type}`: bg_light / bg_flare / bg_only
- **用途**: 方便论文制图时追溯数据来源和参数
```

### 新配置参数说明
```yaml
# configs/config.yaml 关键参数 (已更新)
generation:
  num_train_sequences: 10           # Step1: 训练用炫光序列数
  num_val_sequences: 5              # Step1: 验证用炫光序列数  
  debug_sequences: 3                # Debug模式序列数
  
  output_paths:
    flare_events: "output/data/flare_events"     # Step1输出
    bg_events: "output/data/bg_events"           # Step2输出
    merge_events: "output/data/merge_events"     # Step2输出

data:
  flare_synthesis:
    duration_range: [0.07, 0.095]               # 炫光事件时长(秒)，预留5ms给Step2随机偏移
    
# 🆕 时间线设计 (100ms固定总长度)
timing_design:
  step1_flare_timing: 0ms开始                 # Step1: 炫光从0开始
  step2_random_offset: [0, 5]ms               # Step2: 随机时间偏移(模拟光源突然打开)
  flare_duration: [70, 95]ms                   # 炫光持续时间，预留5ms给随机偏移  
  total_sequence_length: 100ms                  # 固定总长度
  background_length: 100ms                      # 背景事件长度(固定)
```

## 📊 数据生成详细信息

### DSEC背景事件来源
- **文件位置**: `data/bg_events/*.h5` (7个文件)
- **数据量**: 32.7亿事件，291个1秒时间窗口
- **随机化**: 50-100ms随机时间窗口
- **文件列表**: interlaken_00_c.h5, interlaken_00_g.h5, thun_00_a.h5, zurich_city_00_a.h5, zurich_city_01_a.h5, zurich_city_04_a.h5, zurich_city_07_a.h5

### DVS炫光事件仿真
- **仿真器**: DVS-Voltmeter物理仿真器(唯一保留)
- **仿真器路径**: `simulator/DVS-Voltmeter-main/`
- **参数设置**: k1随机化 5-16范围随机 (扩大事件数量变化范围), 完整6参数DVS346配置
- **Step1时间窗口**: 70-95ms随机长度，从0开始
- **Step2随机偏移**: 0-5ms随机时间偏移（模拟光源突然打开）
- **图像源**: Flare7K数据集，5962张炫光图像
- **闪烁频率**: 100-120Hz基频 ±20Hz变化 (更大变化范围)

### ✅ 反射炫光生成器 (R_flare_generator)
- **功能**: 已成功集成到Step1，自动生成反射炫光补充散射炫光
- **核心组件**:
  - `GLSL_flare_ultra_fast_gpu.py`: ✅ **主要使用** - 极致优化GPU反射炫光生成器
    - PyTorch CUDA实现，11.70 FPS性能
    - 基于GLSL shader算法的完整移植
    - 支持连续光源跟踪和固定种子生成
    - 与现有Flare7K散射炫光无缝融合
  - `test_light_continuity_center.py`: 连续性验证脚本
- **集成方式**: 自动检测散射炫光中的光源位置和颜色，生成对应反射效果
- **🆕 多样性增强**: 10%概率只使用散射炫光（scatter-only），90%概率使用散射+反射融合（scatter+reflection），增加数据集多样性 **[2025-08-29新增]**
- **状态**: ✅ 已集成到主流程，智能启用

### 新输出数据格式 (标准DVS格式)
```python
# 标准DVS H5文件结构 (所有输出文件统一格式)
/events/t: (N,) int64     # 时间戳 (微秒，0-100ms范围)
/events/x: (N,) uint16    # X坐标 (像素)
/events/y: (N,) uint16    # Y坐标 (像素)  
/events/p: (N,) int8      # 极性 {1, -1} (DSEC格式)

# 时间线设计 (100ms统一时长)
flare_events/*.h5:    散射+反射融合炫光事件，时间戳 0-100ms
bg_events/*.h5:       DSEC背景事件，时间戳 0-100ms  
merge_events/*.h5:    背景+炫光合并事件，时间戳 0-100ms

# 🚫 移除的输出
# - 不再有features数组 (无特征提取)
# - 不再有labels数组 (无逐事件标签)
# - 不再有归一化处理 (输出原始数据)
```

## 🛠️ 新Debug模式功能

### 🆕 Step 1 Debug输出 (双路径)
```
output/debug/flare_generation/
└── flare_sequence_XXX/
    ├── events_temporal_0.5x/    # 炫光事件可视化
    ├── source_flare_frames/     # 原始炫光图像序列  
    └── metadata.txt             # 炫光生成元数据

output/debug/light_source_generation/     # 🆕 光源事件Debug
└── light_source_sequence_XXX/
    ├── events_temporal_0.5x/    # 光源事件可视化
    ├── source_light_source_frames/  # 原始光源图像序列
    └── metadata.txt             # 光源生成元数据
```

### ✅ Step 2 完整Debug输出 **[2025-08-28 增强]**
```
output/debug/event_composition/
└── composition_XXX/
    # 🆕 双方法四阶段完整可视化
    ├── simple_stage1_bg_light_events/     # Simple方法 Stage1: BG+Light
    │   ├── temporal_0.5x/ ... temporal_4x/
    │   └── metadata.txt
    ├── simple_stage2_bg_flare_events/     # Simple方法 Stage2: BG+Flare  
    │   ├── temporal_0.5x/ ... temporal_4x/
    │   └── metadata.txt
    ├── physics_stage1_bg_light_events/    # Physics方法 Stage1: BG+Light
    │   ├── temporal_0.5x/ ... temporal_4x/
    │   └── metadata.txt
    ├── physics_stage2_bg_flare_events/    # Physics方法 Stage2: BG+Flare
    │   ├── temporal_0.5x/ ... temporal_4x/
    │   └── metadata.txt
    # Physics方法专用权重图
    ├── weight_map_stage1_bg_light.png     # Stage1权重图A(x,y)可视化
    ├── weight_map_stage2_full_scene.png   # Stage2权重图A(x,y)可视化
    ├── weight_heatmap_stage1_bg_light.png # OpenCV热力图版本
    ├── weight_heatmap_stage2_full_scene.png
    ├── weight_stats_stage1_bg_light.txt   # 权重图统计信息
    └── weight_stats_stage2_full_scene.txt
```

### ✅ 可视化特性 **[2025-08-28 标准化]**
- **多分辨率时间窗口**: 0.5x, 1x, 2x, 4x时间倍数分析
- **✅ 统一极性配色**: ON事件=红色, OFF事件=蓝色 (所有可视化统一标准)
- **PNG帧序列**: 每种分辨率生成30帧以内的可视化
- **🆕 方法对比**: 同时生成Simple和Physics方法的独立可视化
- **🆕 阶段分离**: Stage1(干净场景) 和 Stage2(污染场景) 独立可视化

## 📈 新性能指标 (2025-08-20)

### 🆕 两步架构性能预期
- **Step 1 (炫光生成)**: 预计60-90秒/序列 (移除特征提取开销)
- **Step 2 (事件合成)**: 预计20-40秒/序列 (纯数据合并)
- **总体提升**: 预计比原架构快40-60% (无特征提取)
- **内存使用**: <500MB峰值 (解耦降低内存峰值)
- **文件大小**: 根据事件数量，通常5-15MB/文件

### 🎯 新容量规划
```bash
# 🆕 Debug开发 (推荐)
Step1: 3-5炫光序列
Step2: 对应的背景+合并文件
生成时间: 5-10分钟
存储需求: 50-200MB

# 🆕 小规模实验
Step1: 10-20炫光序列  
Step2: 对应的事件合成
生成时间: 20-40分钟
存储需求: 200MB-1GB

# 🆕 中等规模数据集
Step1: 100-200炫光序列
Step2: 对应的事件合成
生成时间: 2-4小时  
存储需求: 2-8GB

# 🆕 大规模生产
Step1: 1000+炫光序列
Step2: 对应的事件合成
生成时间: 8-15小时
存储需求: 20-100GB
```

## 🔧 故障排除

### 常见问题及解决
1. **环境未激活**: 必须使用指定conda环境
2. **DVS仿真器超时**: 检查simulator/DVS-Voltmeter-main/路径
3. **Flare7K路径错误**: 检查配置中flare7k_path设置
4. **H5文件生成失败**: 检查data/generated_h5/权限
5. **生成速度慢**: 正常现象，单序列需要1-3分钟

### 🆕 验证系统健康
```bash
# 快速系统测试 (5-10分钟)
python test_new_system.py

# 预期输出
✅ Step 1: Generated 3 flare event files  
✅ Step 2: Generated 3 background + 3 merged event files
✅ H5 format compliance verified
✅ Debug visualizations generated

# 手动测试流程
python main.py --step 1 --debug     # 测试Step 1
python main.py --step 2 --debug     # 测试Step 2
```

### 🆕 故障排除步骤
1. **Step 1失败**: 检查DVS仿真器路径和Flare7K数据集
2. **Step 2失败**: 确保Step 1已成功生成炫光事件文件
3. **H5格式错误**: 检查生成的文件是否包含正确的/events/*结构
4. **Debug可视化缺失**: 确保使用--debug标志并检查权限
5. **内存不足**: 减少debug_sequences数量

## 📋 重要文件清单

### 🆕 核心必需文件 (新架构)
```
# 🆕 新架构核心文件
main.py                               # 两步流程主入口 🆕
test_new_system.py                    # 系统测试脚本 🆕
configs/config.yaml                   # 两步模式配置 🔄
src/flare_event_generator.py          # Step1: 炫光生成器 🆕
src/event_composer.py                 # Step2: 事件合成器 🆕

# 复用的支持组件
src/flare_synthesis.py                # 炫光图像合成 ✅
src/dvs_flare_integration.py          # DVS仿真器集成 ✅
src/dsec_efficient.py                 # DSEC数据加载 ✅
src/event_visualization_utils.py      # Debug可视化 ✅
simulator/DVS-Voltmeter-main/         # DVS仿真器 ✅
data/bg_events/                       # DSEC背景数据 ✅
```

### 🗂️ 文件状态说明
```
🆕 新创建文件: 实现两步解耦架构
🔄 修改文件: 适配新架构的配置
✅ 复用文件: 保持原有功能不变
🔒 保留文件: 旧架构文件保留但不再使用 (如unified_dataset.py)
🗑️ 无需文件: feature_extractor.py等后处理相关 (功能已移除)
🧪 试验文件: R_flare_generator/中的UE5相关代码 (开发中)
```

## 🆕 新架构核心优势

### ✅ 设计优势对比 **[2025-08-28 更新]**
```
原架构 (复杂耦合)          →    新架构 (两步解耦 + 双阶段独立合成)
├── 复杂的特征提取          →    ✅ 移除特征提取，输出原始数据
├── 复杂的标签生成          →    ✅ 移除逐事件标签
├── 单体生成流程            →    ✅ 解耦为两个独立步骤
├── 二元简单合成            →    ✅ 双阶段独立合成 (BG+Light | BG+Flare)
├── 调试困难                →    ✅ 完整Debug: 双方法四阶段可视化
├── 修改合成策略困难        →    ✅ Step2可独立修改合成策略
├── 文件匹配不稳定          →    ✅ 智能前缀匹配算法
├── Physics方法Bug          →    ✅ 完全修复：epsilon类型+逻辑错误
└── 特征格式固定            →    ✅ 标准DVS格式，通用性强
```

### 🚀 未来扩展能力
- **Step 1**: 可独立优化炫光生成策略，不影响Step 2
- **Step 2**: ✅ 已支持三元合成，后续可升级基于物理的合成算法
- **合成模式**: 当前简单模式 → 未来物理模式（可配置切换或双路输出）
- **输出格式**: DVS标准格式可直接用于其他DVS工具链
- **并行能力**: 两步可在不同机器上并行运行
- **调试友好**: 完整的可视化和元数据支持，便于算法开发

## 🎬 论文可视化演示工具 **[2025-09-04 新增]**

### 📋 `paper_visualization_demo.py` - 论文图表专用生成器
**功能**: 一键生成完整两步流程的所有可视化文件，专门为学术论文制作图表设计

**核心特性**:
- ✅ **完整流程自动化**: 自动运行Step1+Step2并收集所有可视化
- ✅ **8阶段完整展示**: 从原始图片到最终合成事件的完整链路
- ✅ **成对可视化保证**: 通过序列名共享确保炫光-光源事件完美配对
- ✅ **双方法对比**: 同时生成Simple和Physics方法结果
- ✅ **标准化输出**: 统一目录结构和文件命名，便于论文制图

**使用方法**:
```bash
# 激活环境
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# 一键生成论文可视化 (15-30分钟)
python paper_visualization_demo.py

# 输出目录: output/paper_visualization_demo/
# ├── 0_original_images/           # 原始Flare7K图片
# ├── 1_flare_frames/              # 炫光视频帧
# ├── 2_light_source_frames/       # 光源视频帧  
# ├── 3_flare_events_visualization/ # 炫光事件可视化
# ├── 4_light_source_events_visualization/ # 光源事件可视化
# ├── 5_background_events_visualization/   # 背景事件可视化
# ├── 6_composed_simple_visualization/     # Simple方法结果
# ├── 7_composed_physics_visualization/    # Physics方法结果
# └── 8_metadata/                   # 权重图和统计信息
```

**成对保证机制**:
- **序列名共享**: Step1生成序列信息，Step2使用相同序列名
- **时间戳对齐**: 统一编号系统 (`frame_001.png, events_001.png`)
- **Debug追踪**: 自动从debug输出收集对应可视化文件
- **完美同步**: 基于共享"剧本"确保炫光-光源事件完全一致

**论文制图建议**:
1. 使用0-2目录展示输入到渲染的过程
2. 使用3-4目录展示DVS仿真结果对比  
3. 使用6-7目录展示不同合成方法效果
4. 使用8目录中的权重图分析Physics方法原理

## 🆕 真实炫光数据提取工具 **[2025-09-08 新增]**

### 📋 `extract_real_flare_samples.py` - 真实炫光事件提取器
**功能**: 从真实DSEC炫光数据中提取100ms随机时间窗口，输出标准DVS H5格式 + 完整可视化

**核心特性**:
- ✅ **智能随机采样**: 基于随机起始索引的高效提取方法
- ✅ **内存优化**: 避免加载整个大文件，分批处理实现内存可控
- ✅ **强制可视化**: 每个H5文件都生成对应的密度图和统计分析
- ✅ **标准DVS格式**: `/events/t,x,y,p` 时间戳归一化到0-100ms
- ✅ **完整元数据**: 包含源文件、随机起始时间、事件数量等信息

**数据源**: `data/flare_events/` (2个大型真实炫光H5文件，18亿事件总量)

**使用方式**:
```bash
# 环境激活
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# 快速测试（10个样本，10-20分钟）
python extract_real_flare_samples.py --num_samples 10

# 大批量生成（100个样本，1.5-3小时）
python extract_real_flare_samples.py --num_samples 100

# 分析可用数据
python extract_real_flare_samples.py --analyze
```

**输出结构**:
```
output/real_flare_samples/
├── h5_files/                                    # 标准DVS H5文件
│   └── real_flare_zurich_city_03_a_t24057ms_*.h5
└── visualizations/                              # 对应可视化
    └── zurich_city_03_a_t24057ms/
        ├── event_density_annotated.png         # 带统计的可视化
        ├── event_density_overview.png          # 纯密度图
        ├── event_statistics.txt                # 详细统计
        └── metadata.txt                        # 完整元数据
```

**关键技术实现**:
- **随机起始索引**: 避免时间戳搜索，直接基于索引随机采样
- **分批查找结束位置**: 10万事件批次查找100ms窗口结束点
- **高效随机采样**: 使用`shuffle + slice`代替低效的`np.random.choice`
- **内存采样可视化**: 对超过100万事件进行采样绘制，保持可视化质量

**用途**: 为去炫光算法提供真实场景下的测试数据，每个H5文件都有可视化便于数据质量判断

## 💡 重启后快速上手

### ✅ 系统快速验证 **[2025-08-28 标准流程]**
```bash
# 1. 激活环境
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# 2. ✅ 推荐：完整流程测试 (10-20分钟)
python main.py --debug

# 3. 手动分步调试
python main.py --step 1 --debug    # 生成炫光+光源事件
python main.py --step 2 --debug    # 双阶段事件合成

# 4. 检查输出 (新架构路径)
ls -la output/data/flare_events/                    # Step1: 炫光事件
ls -la output/data/light_source_events/             # Step1: 光源事件  
ls -la output/data/simple_method/                   # Step2: Simple方法结果
ls -la output/data/physics_method/                  # Step2: Physics方法结果
ls -la output/debug/                                # 完整debug可视化
```

### 🎯 核心记忆点 **[2025-08-28 完整版]**
- ✅ **两步解耦**: Step1散射+反射融合炫光生成，Step2双阶段独立事件合成
- ✅ **双阶段合成**: Stage1(BG+Light干净场景) + Stage2(BG+Flare污染场景)
- ✅ **智能匹配**: 前缀匹配算法，自动配对 flare_xxx.h5 ↔ light_source_xxx.h5
- ✅ **双方法支持**: Simple简单合成 + Physics概率门控 ⚠️ **非真实物理**
- ✅ **Bug完全修复**: epsilon类型转换 + Stage2逻辑错误已解决
- ✅ **标准DVS格式**: `/events/t,x,y,p` 原始数据输出
- ✅ **100ms统一时长**: 所有输出文件时间戳范围0-100ms  
- ✅ **完整Debug**: 双方法四阶段独立可视化 + Physics权重图
- ✅ **统一配色**: ON事件=红色, OFF事件=蓝色 (所有可视化标准)
- ✅ **无后处理**: 移除特征提取和标签生成，专注原始事件数据
- ✅ **Physics工作正常**: 概率筛选满足当前需求，未来可优化为真实物理仿真

### 🎯 关键参数设置
```yaml
# DVS仿真参数
k1_randomization: 5.0 - 16.0     # 扩大事件数量变化范围
flare_frequency: 100-120Hz ± 20Hz # 更大频率变化范围

# 时间线设计  
flare_duration: 70-95ms          # 炫光持续时间(预疕5ms给Step2随机偏移)
step1_start_offset: 0ms          # Step1: 固定从0开始
step2_random_offset: 0-5ms       # Step2: 随机时间偏移(模拟光源突然打开)
total_sequence_length: 100ms     # 统一输出长度

# 散射+反射融合设定
glsl_reflection_enabled: true    # 启用GLSL反射炫光
sequence_fixed_seed: true        # 序列级固定种子确保连续性
light_detection_pixels: 50       # 光源检测使用最亮50像素
vectorized_processing: true      # 向量化光源检测优化
```

## ✅ 已完成的架构改动 **[2025-08-28]**

### ✅ Step 1: 双事件同步生成 **[完全实现]**
- **同步炫光事件生成**: `output/data/flare_events/*.h5` (散射+反射融合)
- **同步光源事件生成**: `output/data/light_source_events/*.h5` (纯光源)
- **完美同步机制**: 共享"剧本"架构，确保时间戳和空间完全一致
- **标准DVS格式输出**: `/events/t,x,y,p` 格式，兼容所有DVS工具链

### ✅ Step 2: 双阶段独立事件合成 **[完全实现+Bug修复]**
- **正确架构逻辑**: Stage1(BG+Light) | Stage2(BG+Flare) 独立合成
- **双方法支持**: Simple直接合成 + Physics智能概率门控
- **智能文件匹配**: 前缀匹配算法，自动配对对应的炫光和光源文件
- **完整Debug系统**: 双方法四阶段独立可视化 + Physics权重图分析

### 🔮 Step 2 物理模拟算法优化空间 **[深度分析 2025-08-28]**

#### 📊 当前Physics方法的实现分析

**当前实现状态**:
- **Simple方法**: `np.vstack([background, flare])` - 直接事件列表合并 ✅ 简单有效
- **Physics方法**: 权重图A(x,y) + 概率门控 ✅ **工作正常，满足当前需求**

#### 🔮 Physics方法的未来优化方向 **[仅作记录，无需主动修复]**

**优化方向1: A(x,y)可改进为时变权重** 
```python
# 当前实现（工作正常）
A = Y_est2 / (Y_est1 + Y_est2 + epsilon)  # 静态权重图

# 未来优化潜力:
# 1. 时变扩展: A(x,y) → A(x,y,t) 提供更精确的时域建模
# 2. 物理建模: 用真实光强而非事件计数进行权重估计
# 3. 时域连续性: 保持不同时间事件的时序关系
```

**优化方向2: 概率门控可改进为累积触发**
```python
# 当前实现（有效且简单）
prob_keep = A[y, x]  # 概率性保留事件
mask = np.random.rand(len(events)) < prob_keep  # 随机筛选

# 未来物理仿真潜力:
# - 累积阈值: 基于DVS传感器真实的光照累积和阈值触发机制
# - 时域处理: 按时间顺序处理事件，模拟真实传感器行为
# ⚠️ 注意: 此为研究级优化，当前方法已充分满足应用需求
```

#### 🎯 未来真实物理方法设计参考 **[研究级，非必需实现]**

**设计思路**: 完全模拟DVS传感器的物理过程（仅供参考）
```python
# 伪代码: 真正的物理合成算法
def physics_merge_true(background_events, flare_events):
    """基于DVS物理原理的事件合成"""
    
    # 1. 时空分辨率网格化
    pixel_accumulators = np.zeros((H, W))  # 每像素的光强累积器
    last_event_time = np.zeros((H, W))     # 每像素最后一次事件时间
    
    # 2. 按时间顺序处理所有事件
    all_events = merge_and_sort_by_time(background_events, flare_events)
    output_events = []
    
    for event in all_events:
        x, y, t, p = event
        
        # 3. 累积该像素的光照变化 (关键：时变A(x,y,t))
        intensity_contrib = get_intensity_at_pixel_time(x, y, t)
        pixel_accumulators[y, x] += intensity_contrib * p
        
        # 4. 检查是否触发DVS阈值 (物理原理)
        if abs(pixel_accumulators[y, x]) >= DVS_THRESHOLD:
            # 输出事件，重置累积器
            output_event = (x, y, t + random_jitter(), sign(pixel_accumulators[y, x]))
            output_events.append(output_event)
            pixel_accumulators[y, x] = 0  # 重置
            last_event_time[y, x] = t
    
    return output_events
```

**真正物理方法的特征**:
- **时变权重**: A(x,y,t)根据当前时刻的光照条件动态计算
- **累积触发**: 不删除事件，而是累积光照变化直到超过DVS阈值
- **时域连续性**: 考虑像素历史状态和不应期效应
- **真实时间抖动**: 基于传感器物理延迟的时间偏移

#### 📊 三种方法的比较分析

| 方法 | 物理准确性 | 计算复杂度 | 适用场景 |
|------|-----------|-----------|----------|
| **Simple** | 低 (直接叠加) | 最低 | 快速原型、基础验证 |
| **Physics (当前)** | 中 (概率近似) | 中等 | 算法对比、消融实验 |
| **Physics (真实)** | 高 (物理仿真) | 最高 | 高精度研究、最终产品 |

#### 🔄 实现优先级建议

**阶段1: 保持现状** ✅ **[推荐状态]**
- Simple方法: 稳定可靠的baseline
- Physics方法: 概率筛选已满足当前需求
- 用途: 完成完整流程验证，炫光去除模型训练
- **⚠️ 重要**: 无明确指令时，请勿主动优化Physics方法

**阶段2: 真实物理实现** 🔮 **[可选优化，需明确指令]**
- 基于累积阈值的真实DVS物理模拟
- 时变权重A(x,y,t)的精确计算
- 支持三种方法输出: Simple | Physics-Prob | Physics-True

**阶段3: 高级优化** 🚀 **[研究方向]**
- 传感器噪声建模
- 像素间串扰效应
- 温度和老化影响

## 🔬 消融实验：6种事件合成方法 **[2025-09-26 完整实现]**

EventMamba-FX实现了完整的**6种事件合成方法**，支持全面的消融实验分析：

### 🎯 6种方法的设计矩阵
| 方法 | 合并方式 | 时间扰动 | 权重图分段 | 用途 |
|------|----------|----------|------------|------|
| **simple** | 直接合并 | ❌ | ❌ | 基线方法 |
| **simple_timeRandom** | 直接合并 | ✅ | ❌ | 验证时间扰动效果 |
| **physics_noRandom** | 概率门控 | ❌ | ❌ | 纯物理门控 |
| **physics** | 概率门控 | ✅ | ❌ | 标准物理方法 |
| **physics_noRandom_noTen** | 概率门控 | ❌ | ❌ | 兼容性方法 |
| **physics_full** | 概率门控 | ✅ | ✅ 10段 | 时变物理方法 |

### 🔬 消融实验控制变量
- **合并方式**: 直接合并 vs 基于权重图A(x,y)的概率门控
- **时间扰动**: 无扰动 vs ±10μs随机时间抖动
- **权重图分段**: 整体权重图 vs 时变权重图A(x,y,t) (10个时间段)

## 🆕 Physics_Full时变物理合成算法 (原Physics2)

### 核心创新
EventMamba-FX首个**时变权重图**事件合成方法，将静态权重图A(x,y)升级为时变权重图A(x,y,t)：

- **✅ 时间分段处理**: 将100ms事件序列分为N段(默认10段)，每段独立计算权重图
- **✅ 时变权重图**: 每个时间段计算专门的A(x,y,t_seg)，真正实现时间自适应
- **✅ 概率门控优化**: 每段使用对应的权重图进行概率筛选，更精确的事件控制
- **✅ 内存管理**: 分段处理+垃圾回收，避免大内存峰值和显存溢出
- **✅ 完整时变可视化**: 独有的时变权重图网格显示+统计分析

### 🎯 核心技术优势
```python
# 时变权重图核心算法
for seg_idx in range(num_segments):
    seg_events1, seg_events2 = extract_segment_events(seg_idx)
    A_seg = compute_segment_weight_map(seg_events1, seg_events2)  # 独立权重图
    merged_seg = apply_segment_gating(seg_events1, seg_events2, A_seg)
```

### 📊 实测性能验证 **[2025-09-26]**
- **事件筛选效果**: 比Simple方法减少8.1%事件(188,270个)，优于Physics方法
- **时变特性**: 10个时间段权重变化范围3.7%-10.5%，显示2.8倍动态范围
- **时间扰动**: ±10μs随机抖动，模拟真实DVS时间精度
- **内存安全**: 分段处理确保内存可控，适合长序列处理

### 🔬 配置参数
```yaml
# configs/config.yaml - Physics2专用配置
composition:
  merge_method: "physics2"                   # 启用Physics2方法
  generate_both_methods: true                # 同时生成对比方法
  
  physics2_params:
    num_temporal_segments: 10               # 时间分段数 (10段 = 每段10ms)
    background_event_weight: 0.2            # 背景事件权重
    light_source_event_weight: 1.0          # 光源事件权重  
    flare_intensity_multiplier: 1.0         # 炫光事件权重倍数
    temporal_jitter_us: 10                  # 时间抖动范围 (微秒)
    epsilon: 1e-9                          # 数值稳定性小量
    stochastic_strength: 0.1                # 调制随机性强度
```

### 📁 消融实验输出结构
```bash
# 🆕 6种方法的完整输出
output/data/
├── simple_method/                           # 1. 直接合并
├── simple_timeRandom_method/                # 2. 直接合并+时间扰动
├── physics_noRandom_method/                 # 3. 整体A+无扰动
├── physics_method/                          # 4. 整体A+时间扰动
├── physics_noRandom_noTen_method/           # 5. 整体A+无扰动+无分段
└── physics_full_method/                     # 6. 分段A+时间扰动
    ├── background_with_light_events/        # Stage1: 干净场景 (BG+Light)
    │   └── composed_XXXXX_bg_light.h5
    └── background_with_flare_events/        # Stage2: 炫光污染场景 (BG+Flare)
        └── composed_XXXXX_bg_flare.h5

# 🔬 Debug可视化输出 (仅Debug模式)
output/debug/event_composition/composition_XXX/
├── {method}_stage1_bg_light_events/         # 每种方法的Stage1可视化
├── {method}_stage2_bg_flare_events/         # 每种方法的Stage2可视化
├── weight_map_stage*_{method}.png           # physics*方法的权重图
├── temporal_weight_maps_stage*_{method}.png # physics_full方法的时变权重图
├── temporal_weight_stats_stage*_{method}.txt # physics_full方法的统计
└── composition_metadata.txt                # 合成元数据
```

### 🚀 消融实验使用方式

#### 🔬 Debug模式 (完整可视化)
```bash
# 激活环境
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# 消融实验Debug版本 - 生成所有6种方法+完整可视化
python run_ablation_debug.py

# 输出: 6种方法的H5文件 + 完整debug可视化
# 用途: 算法开发、论文图表制作、深度分析
```

#### ⚡ 生产模式 (高效批量)
```bash
# 消融实验生产版本 - 无可视化，3-5倍速度提升
python run_ablation_production.py

# 用途: 大规模数据集生成、训练数据制作
# 特点: 批量处理、内存优化、长时间稳定运行
```

#### 🎯 单一方法测试
```bash
# 测试单一方法 (不进行消融实验)
python main.py --step 2 --debug

# 修改configs/config.yaml中的merge_method和generate_both_methods
```

### 🔧 已修复的关键Bug
- **✅ generate_both_methods支持**: 修复了原代码硬编码只支持simple+physics的问题
- **✅ 时变可视化**: 完整的10段权重图网格显示和统计分析
- **✅ 内存管理**: 分段垃圾回收避免内存溢出
- **✅ Debug路径**: Physics2专用的debug可视化路径和文件命名
- **🆕 6种方法完整支持**: 实现完整的消融实验排列组合
- **🆕 批量生成优化**: Debug和生产模式分离，支持高效批量处理

### 🎊 消融实验价值
- **simple vs simple_timeRandom**: 验证时间扰动对直接合并的影响
- **physics_noRandom vs physics**: 验证时间扰动对物理门控的作用
- **physics vs physics_full**: 验证时变权重图相对于静态权重图的优势
- **所有physics*方法**: 验证概率门控的事件筛选效果
- **完整6种对比**: 支持论文中的全面消融实验分析

### 🎯 架构改动的核心价值
```mermaid
graph TD
    subgraph "✅ 正确架构 (双阶段独立合成)"
        A1[背景事件] --> C1[Stage1合成]
        B1[光源事件] --> C1
        A1 --> C2[Stage2合成]
        E1[炫光事件] --> C2
        
        C1 --> F1[背景+光源 - 干净场景]
        C2 --> F2[背景+炫光 - 污染场景]
        
        F1 -.->|训练目标| H1[炫光去除模型]
        F2 -.->|输入| H1
    end
    
    subgraph "❌ 错误架构 (嵌套合成) - 已修复"
        A2[背景事件] --> C3[Stage1]
        B2[光源事件] --> C3
        C3 --> G1[背景+光源]
        G1 --> C4[Stage2错误]
        E2[炫光事件] --> C4
        C4 --> G2[三者混合 - 错误!]
    end
```

### ⚠️ 实现注意事项
1. **Step 1 修改**:
   - 需要读取Flare7K光源图片文件夹结构
   - 确保光源与炫光的时间同步和空间一致性
   - DVS仿真器需要同时处理两种图像序列

2. **Step 2 修改**:
   - 重新设计事件合成逻辑
   - 确保光源事件不会在去炫光过程中被误删
   - 可能需要时间戳对齐和空间注册

3. **数据格式兼容性**:
   - 保持现有DVS H5格式不变
   - Debug可视化需要支持三种事件类型显示
   - 文件命名规范需要明确区分

### 🔄 迁移计划
- **阶段1**: 保持当前系统稳定运行
- **阶段2**: 扩展Step 1支持光源事件生成
- **阶段3**: 重构Step 2事件合成策略
- **阶段4**: 完整测试和debug可视化适配


## ✅ 散射+反射炫光融合系统 + 同步光源事件系统 **[完整实现]**

### 核心技术实现
**完整同步生成流程**：
```
Flare7K图片配对 → 共享"剧本"生成 → 并行视频渲染 → 同步DVS仿真 → 对齐H5事件数据
```

**关键技术要点**：
1. **"剧本"式架构**: 预先生成所有随机参数（频闪、运动、变换、反射），确保完美同步
2. **图片完美配对**: Flare7K的Compound_Flare ↔ Light_Source同名配对机制
3. **确定性渲染**: transform_seed固定确保torchvision变换可重现
4. **反射炫光连续性**: 序列级固定参数（噪声纹理、尺寸、种子）确保平滑变化
5. **光源检测优化**: 最亮50像素平均位置 + 炫光区域颜色平均（向量化实现）
6. **DVS仿真增强**: 超时300s，k1参数非等概率分布优化

**核心认知**：
- GLSL的time参数是随机种子（非时间），需保持固定；只有light_pos变化实现平滑移动
- 通过分离参数生成与渲染执行，从根本上解决随机性导致的对齐问题

### 🎯 集成状态
- ✅ **完整架构实现**: 散射+反射炫光 + 同步光源事件生成完整流程
- ✅ **完美对齐验证**: 测试显示339帧完美同步，参数完全一致
- ✅ **性能优化**: 向量化光源检测，消除Python循环瓶颈  
- ✅ **连续性保证**: 参照test_light_continuity_center.py实现平滑反射变化
- ✅ **错误处理**: GLSL失败不影响散射炫光正常生成
- ✅ **双路径Debug**: 独立的炫光和光源事件可视化支持

## 🔬 物理混合模型 - 新一代事件合成算法 **[2025-08-27 实现完成]**

### 核心特性
- **✅ 动态背景强度估计**: 不再假设背景光强恒定，使用事件密度动态估计每个像素的背景活跃度
- **✅ 权重图概率门控**: 基于权重图A(x,y)进行概率门控，物理上模拟真实DVS传感器的事件生成过程
- **✅ 双方法并行输出**: 同时生成Simple和Physics方法结果，便于对比分析和消融实验
- **✅ 独立文件夹隔离**: 不同方法的结果输出到独立目录，避免数据混乱和后处理问题
- **✅ 完整Debug可视化**: 生成权重图A(x,y)的热力图和统计分析，提供深度算法洞察

### 🧠 算法核心原理

#### 动态光强估计
```python
# 不再使用固定权重，而是基于事件密度估计
Y_est1 = np.zeros((H, W))  # 背景事件强度图
Y_est2 = np.zeros((H, W))  # 炫光/光源事件强度图

# 每个像素累积对应权重
np.add.at(Y_est1, (y1, x1), weight1)  # 背景权重0.2
np.add.at(Y_est2, (y2, x2), weight2)  # 炫光权重1.0
```

#### 权重图计算
```python
# A(x,y) 代表第二个事件流(炫光/光源)的主导权
A = Y_est2 / (Y_est1 + Y_est2 + epsilon)

# 物理意义: A接近1表示该像素被炫光主导，接近0表示被背景主导
```

#### 概率门控机制
```python
# 背景事件保留概率 = 1 - A(x,y)
prob_keep1 = 1.0 - A[events1_y, events1_x] 
mask1 = np.random.rand(len(events1)) < prob_keep1

# 炫光事件保留概率 = A(x,y)  
prob_keep2 = A[events2_y, events2_x]
mask2 = np.random.rand(len(events2)) < prob_keep2
```

### 📊 配置参数详解

```yaml
# configs/config.yaml - 新增配置节
composition:
  # 合成方法选择
  merge_method: "simple"                    # 主要方法: "simple" 或 "physics"
  generate_both_methods: false             # 是否同时生成两种方法的结果
  
  # 物理混合模型参数
  physics_params:
    background_event_weight: 0.2            # 背景事件权重 (用于强度估计)
    light_source_event_weight: 1.0          # 光源事件权重 (用于强度估计)  
    flare_intensity_multiplier: 1.0         # 炫光事件权重倍数
    temporal_jitter_us: 10                  # 时间抖动范围 (微秒) - 基于DVS346真实jitter规格
    epsilon: 1e-9                          # 数值稳定性小量
```

### 🎯 新输出结构

```bash
# 双方法独立输出目录
output/data/
├── simple_method/                          # 传统简单合成方法
│   ├── background_with_light_events/       # Stage1: 背景+光源
│   └── full_scene_events/                  # Stage2: +炫光
└── physics_method/                         # 🆕 物理混合方法  
    ├── background_with_light_events/       # Stage1: 物理合成背景+光源
    └── full_scene_events/                  # Stage2: 物理合成完整场景

# 🆕 权重图Debug可视化
output/debug/event_composition/
└── composition_XXX/
    ├── weight_map_stage1_bg_light.png      # Stage1权重图可视化
    ├── weight_map_stage2_full_scene.png    # Stage2权重图可视化
    ├── weight_heatmap_stage1_bg_light.png  # OpenCV热力图版本
    ├── weight_heatmap_stage2_full_scene.png # OpenCV热力图版本
    ├── weight_stats_stage1_bg_light.txt    # 权重图统计信息
    └── weight_stats_stage2_full_scene.txt  # 权重图统计信息
```

### 🔍 性能对比实测结果 (2025-08-27)

#### 事件数量对比
```
序列1 (小规模炫光):
- Simple方法:  Stage1=547,852  Stage2=1,627,562
- Physics方法: Stage1=542,916  Stage2=1,320,397  
- 减少率: Stage1=-0.9%  Stage2=-18.9%

序列2 (大规模炫光):  
- Simple方法:  Stage1=1,505,702  Stage2=5,790,248
- Physics方法: Stage1=1,402,656  Stage2=4,533,013
- 减少率: Stage1=-6.9%  Stage2=-21.7%
```

#### 权重图统计特征
```
Stage1 (背景+光源):
- 平均权重: 0.026  
- 标准差: 0.157
- 非零像素: 2.63% (8,087/307,200)

Stage2 (完整场景):  
- 平均权重: 0.172
- 标准差: 0.359  
- 非零像素: 19.41% (59,640/307,200)
```

### 🚀 使用指南

#### 快速测试物理模型
```bash  
# 激活环境
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# 测试物理混合模型 (需要先运行Step1生成数据)
python test_physics_composer.py

# 预期输出:
# ✅ Physics composition test completed successfully!
# 🔍 Generated weight maps and statistics files  
# 📁 Both simple and physics method outputs available
```

#### 配置调整建议
```yaml
# 背景主导场景 (城市街道等)
background_event_weight: 0.5    # 提高背景权重
light_source_event_weight: 1.0  
flare_intensity_multiplier: 0.8  # 降低炫光权重

# 炫光主导场景 (强烈太阳光等)  
background_event_weight: 0.2    # 降低背景权重
light_source_event_weight: 1.0
flare_intensity_multiplier: 1.5  # 提高炫光权重
```

### 🧪 验证和调试

#### 验证命令
```bash
# 检查输出文件
ls -la output/data/simple_method/background_with_light_events/
ls -la output/data/physics_method/background_with_light_events/

# 查看权重图统计
cat output/debug/event_composition/composition_000/weight_stats_stage1_bg_light.txt
cat output/debug/event_composition/composition_000/weight_stats_stage2_full_scene.txt

# 对比事件数量
python -c "
import h5py
simple = h5py.File('output/data/simple_method/full_scene_events/composed_xxx_full_scene.h5', 'r')
physics = h5py.File('output/data/physics_method/full_scene_events/composed_xxx_full_scene.h5', 'r')
print(f'Simple: {len(simple[\"/events/t\"])} events')  
print(f'Physics: {len(physics[\"/events/t\"])} events')
print(f'Reduction: {(1-len(physics[\"/events/t\"])/len(simple[\"/events/t\"]))*100:.1f}%')
"
```

### 📈 核心优势总结

1. **🧠 更符合物理原理**: 动态估计背景活跃度，而非假设恒定强度
2. **🎯 智能事件筛选**: 基于局部权重进行概率门控，避免粗暴的全局合并
3. **📊 深度可视化**: 权重图A(x,y)提供算法行为的直观洞察
4. **⚖️ 灵活平衡**: 可配置的权重参数适应不同场景需求
5. **🔬 科研友好**: 双方法对比输出，便于消融实验和效果验证
6. **🛡️ 向后兼容**: 保持原有Simple方法，确保稳定性和兼容性

### 💡 应用建议

- **数据集生成**: 使用Physics方法生成更真实的训练数据  
- **算法验证**: 对比Simple和Physics方法的效果差异
- **参数调优**: 根据权重图分布调整physics_params参数
- **场景适配**: 根据应用场景(室内/室外/强光/弱光)调整权重配置

### ✅ 已修复问题 **[2025-08-28]**

**问题状态**: ✅ **完全修复** - 两个关键Bug已解决

#### 🐛 Bug #1: Stage2逻辑错误 **[已修复]**
- **问题**: Stage2错误地使用 `(BG+Light) + Flare` 嵌套合成
- **修复**: Stage2正确使用 `BG + Flare` 独立合成
- **价值**: 为炫光去除任务提供正确的训练数据配对 (污染场景↔干净场景)

#### 🐛 Bug #2: NumPy数据类型转换错误 **[已修复]**
- **根本原因**: 配置文件中 `epsilon: 1e-9` 被YAML解析为字符串类型
- **错误症状**: `ufunc 'add' did not contain a loop with signature matching types (dtype('float32'), dtype('<U4'))`
- **修复方案**: 在`_merge_events_physics`中强制转换 `epsilon = float(epsilon_raw)`
- **结果**: Physics方法完全正常工作，智能概率门控生效

#### 📊 验证结果 **[2025-08-28]**
- ✅ **Simple方法**: 正常工作，生成所有输出和可视化
- ✅ **Physics方法**: 完全修复，智能事件筛选率5-10%
- ✅ **权重图生成**: 成功生成A(x,y)热力图可视化
- ✅ **双阶段输出**: 
  - Stage1: `background_with_light_events/` (干净场景)
  - Stage2: `background_with_flare_events/` (炫光污染场景)

#### 🔧 关键修复代码
```python
# 修复1: Stage2正确逻辑
s2_merged = self.merge_events(background_events_project,  # BG + Flare
                              flare_events_project, ...)

# 修复2: epsilon类型转换
epsilon = float(params.get('epsilon', 1e-9))  # 强制转换为float
```

**当前状态**: 🎉 **EventMamba-FX Two-Step Generator完全正常工作！**

**✅ Physics方法状态**: 当前Physics方法工作正常，基于概率门控提供有效的事件筛选。未来可选优化为真实DVS物理仿真（累积阈值触发+时变权重），但当前实现已充分满足流程验证和对比实验需求。

## ✅ 调制随机性功能 **[2025-08-28 新增]**

**Physics方法增强**: 在权重图A(x,y)计算中添加桥形噪声调制器，在不确定区域(A≈0.5)引入随机性，在确定区域(A=0/1)保持稳定。

**配置参数**: `configs/config.yaml` → `stochastic_strength: 0.1`（推荐设置）
**实现位置**: `src/event_composer.py` → `_merge_events_physics`方法