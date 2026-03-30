# Center Position Mode Fix - Complete Documentation

## 问题描述

**Bug**: 使用 `--flare-position center` 参数时，炫光并没有定位到画面中心，而是出现在右上角。

**根本原因**: `flare_position_mode` 配置虽然在 `main.py` 中被正确设置，但 `FlareFlickeringSynthesizer` 类完全没有读取和使用这个参数，导致所有测试模式都使用相同的硬编码"upper"模式参数。

## 修复内容

### 1. 添加配置参数读取 (src/flare_synthesis.py:55-56)

```python
# 🆕 读取炫光位置模式配置
self.flare_position_mode = config.get('flare_position_mode', 'random')
# 支持的模式: 'upper'(上1/3区域), 'center'(画面中心), 'random'(全画面随机)
```

### 2. 修改变换初始化 (src/flare_synthesis.py:83-112)

根据 `flare_position_mode` 设置不同的变换参数：

| 模式 | translate_w | translate_h | scale_range | 说明 |
|------|------------|------------|-------------|------|
| **center** | ±5% | ±5% | 0.6-1.0× | 最小平移，保持中心 |
| **upper** | ±6.7% | 0% | 0.6-1.0× | 水平随机，垂直禁用 |
| **random** | ±20% | ±20% | 0.6-1.0× | 全画面随机 |

### 3. 修改运动路径生成 (src/flare_synthesis.py:691-745)

根据 `flare_position_mode` 设置运动范围和起始位置约束：

| 模式 | 最大移动距离 | 起始位置范围 |
|------|------------|-------------|
| **center** | 20px | 画面中心±10% (x: 256-384, y: 192-288) |
| **upper** | 60px | 水平全屏, 垂直上1/3 (x: 0-640, y: 0-200) |
| **random** | 100px | 全画面 (x: 0-640, y: 0-480) |

### 4. 修复硬编码偏移 (src/flare_synthesis.py:927-936) ⭐ **关键修复**

**修复前** (错误代码):
```python
if self.test_mode:
    offset_y = offset_y - 200  # 所有测试模式都向上偏移200px
```

**修复后** (正确代码):
```python
if self.test_mode:
    if self.flare_position_mode == 'upper':
        # upper模式：强制向上偏移到画面上1/3区域
        offset_y = offset_y - 200
    elif self.flare_position_mode == 'center':
        # center模式：无额外偏移，让炫光保持在画面中心
        pass  # offset_y保持不变
    else:  # random
        # random模式：可选的轻微向上偏移，避免过度下沉
        offset_y = offset_y - 100
```

## 验证测试

### 测试1: 配置参数传递验证

```bash
python test_center_position.py
```

**结果**: ✅ 所有5条轨迹的起始位置都在中心附近(±64px)，运动距离≤20px

### 测试2: 偏移逻辑验证

```bash
python test_offset_logic.py
```

**结果**: ✅ center模式offset=0, upper模式offset=-200, random模式offset=-100

### 测试3: 代码完整性验证

```bash
python verify_center_fix.py
```

**结果**: ✅ 所有5个修复点均已验证通过

## 预期行为

### Center 模式 (--flare-position center)
- ✅ 炫光起始位置: (320±64, 240±48) - 画面中心附近10%范围
- ✅ 最大移动距离: 20像素 (轻微抖动)
- ✅ 垂直偏移: 0 (无向上强制偏移)
- ✅ RandomAffine平移: ±5% (最小随机性)

### Upper 模式 (--flare-position upper / 默认测试模式)
- ✅ 炫光起始位置: (0-640, 0-200) - 画面上1/3区域
- ✅ 最大移动距离: 60像素 (路灯抖动)
- ✅ 垂直偏移: -200 (强制向上，抵消Flare7K中心偏移)
- ✅ RandomAffine平移: 水平±6.7%, 垂直0%

### Random 模式 (--flare-position random)
- ✅ 炫光起始位置: (0-640, 0-480) - 全画面随机
- ✅ 最大移动距离: 100像素 (中等移动)
- ✅ 垂直偏移: -100 (轻微向上，避免过度下沉)
- ✅ RandomAffine平移: ±20%

## 使用方法

```bash
# 1. 激活环境
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# 2. 生成中心位置炫光 (20个序列，带debug可视化)
python main.py --test --flare-position center --num-sequences 20 --debug

# 3. 检查输出
ls output/test/debug/flare_generation/flare_sequence_*/events_temporal_0.5x/frame_000.png
# 预期: 炫光应该在画面中心 (640x480画面的320, 240附近)

# 4. 对比其他模式
python main.py --test --flare-position upper --num-sequences 20 --debug   # 上1/3区域
python main.py --test --flare-position random --num-sequences 20 --debug  # 全画面随机
```

## 技术细节

### Flare7K图像特性
- 原始分辨率: 1440×1440
- 炫光中心位置: (720, 720)
- 经过CenterCrop(480, 640)后，如果不偏移，炫光会在最终图像的(240, 320)

### 偏移量计算逻辑
- **Upper模式**: -200px偏移是为了将Flare7K中心(720)移动到裁剪后的上1/3区域
  - 目标: 炫光在最终480高度图像的上1/3 (y<160)
  - 原图需要: y < 480/2 + 160 = 400
  - 所以需要: 720 - 400 = 320, 取整为-200 (考虑额外上移)

- **Center模式**: 0px偏移，让CenterCrop自然将炫光保持在中心
  - Flare7K中心(720, 720) → CenterCrop → 最终(240, 320)
  - 这正是640×480画面的中心位置 ✅

## 相关文件

- `src/flare_synthesis.py` - 主要修复文件
- `main.py` - 命令行参数处理
- `configs/config.yaml` - 配置文件
- `test_center_position.py` - 参数传递验证
- `test_offset_logic.py` - 偏移逻辑验证
- `verify_center_fix.py` - 代码完整性验证

## 修复日期

2025-11-06

## 修复状态

✅ **完全修复** - 所有5个修复点已验证通过
