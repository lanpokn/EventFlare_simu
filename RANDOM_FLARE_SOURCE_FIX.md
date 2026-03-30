# Random Flare Source Selection Fix

## 问题描述

**Bug**: 测试模式下只读取 `Glare_with_shimmer` (简单眩光)，没有包含 `Compound_Flare` (完整复杂炫光)，导致生成的炫光类型单一。

**用户需求**: 测试模式应该随机选择，既可能是简单的glare，也可能是完整的compound flare。

## 修复内容

### 修改文件：`src/flare_synthesis.py` (line 149-168)

**修复前** (只加载Glare_with_shimmer):
```python
if self.test_mode:
    # 测试模式：使用Glare_with_shimmer (模拟路灯眩光+闪烁)
    compound_dirs = [
        os.path.join(self.flare7k_path, "Flare-R", "Compound_Flare"),
        os.path.join(self.flare7k_path, "Flare7K", "Scattering_Flare", "Glare_with_shimmer")
    ]
```

**修复后** (同时加载两种类型):
```python
if self.test_mode:
    # 测试模式：随机选择Glare_with_shimmer或Compound_Flare (50%概率)
    compound_dirs = [
        # 1. Flare-R/Compound_Flare/ (始终包含)
        os.path.join(self.flare7k_path, "Flare-R", "Compound_Flare"),
        # 2. Flare7K/Scattering_Flare/Glare_with_shimmer/ (眩光+闪烁，简单炫光)
        os.path.join(self.flare7k_path, "Flare7K", "Scattering_Flare", "Glare_with_shimmer"),
        # 3. Flare7K/Scattering_Flare/Compound_Flare/ (完整复杂炫光)
        os.path.join(self.flare7k_path, "Flare7K", "Scattering_Flare", "Compound_Flare")
    ]
    print("🎲 Test mode: Loading both Glare_with_shimmer and Compound_Flare for random selection")
```

## 数据分布

### 测试模式图像源分布

| 目录 | 图像数量 | 占比 | 类型 |
|------|---------|------|------|
| **Flare-R/Compound_Flare** | 962 | ~8.8% | 高质量复杂炫光 |
| **Flare7K/Glare_with_shimmer** | 5,000 | ~45.6% | 简单眩光+闪烁 |
| **Flare7K/Compound_Flare** | 5,000 | ~45.6% | 完整复杂炫光 |
| **总计** | **10,962** | **100%** | - |

### 随机选择机制

- 使用 `random.choice(self.compound_flare_paths)` 从所有图片中随机选择
- **~50% 概率**: 简单眩光 (Glare_with_shimmer)
- **~50% 概率**: 完整复杂炫光 (Compound_Flare from Flare7K + Flare-R)
- 每次生成序列时独立随机选择

## 炫光类型对比

### Glare_with_shimmer (简单眩光)
- **特点**: 眩光+闪烁效果，相对简单
- **分辨率**: 1440×1440
- **适用场景**: 路灯、简单光源
- **复杂度**: 低

### Compound_Flare (完整复杂炫光)
- **特点**: 包含多种光学效果（光晕、光圈、彩虹条纹等）
- **分辨率**: 1440×1440
- **适用场景**: 强光源、复杂光学环境
- **复杂度**: 高

## 训练模式对比

**训练/验证模式** (不变):
- 只使用 `Compound_Flare` (完整复杂炫光)
- 2个目录：Flare-R + Flare7K Scattering
- 总计5,962张图像

**测试模式** (新增):
- 使用 `Glare_with_shimmer` + `Compound_Flare` (混合)
- 3个目录：Flare-R + Glare_with_shimmer + Compound_Flare
- 总计10,962张图像

## 验证方法

```bash
# 验证代码修改
python verify_random_flare_source.py

# 预期输出
# ✅ Test mode message updated
# ✅ Glare_with_shimmer included
# ✅ Compound_Flare included
# ✅ Three directories in test mode
```

## 使用示例

```bash
# 生成测试数据 (自动随机选择炫光类型)
python main.py --test --flare-position center --num-sequences 20 --debug

# 生成的序列会随机包含两种类型:
# - 约50%序列: 简单眩光 (Glare_with_shimmer)
# - 约50%序列: 完整炫光 (Compound_Flare)
```

## 预期效果

生成20个测试序列后：
- ✅ 约10个序列使用简单眩光 (明亮的光斑，较少光学效果)
- ✅ 约10个序列使用完整炫光 (复杂的光晕、光圈、彩虹条纹等)
- ✅ 数据多样性提升，覆盖不同复杂度的炫光场景

## 相关文件

- `src/flare_synthesis.py` - 主要修复文件 (line 149-168)
- `verify_random_flare_source.py` - 验证脚本

## 修复日期

2025-11-06

## 修复状态

✅ **完全修复** - 测试模式现在随机选择两种炫光类型
