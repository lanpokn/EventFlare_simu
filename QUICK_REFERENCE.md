# EventMamba-FX 快速参考 (2025-11-06 更新)

## 🚀 快速开始

```bash
# 激活环境
source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare

# 生成测试数据 (推荐配置 - 白色背景默认)
python main.py --test --flare-position center --num-sequences 20 --debug
```

## 🎨 可视化背景色 (2025-11-06更新)

| 模式 | 默认背景色 | 说明 |
|------|----------|------|
| **--debug** | ⚪ 白色 | 论文友好，默认白色背景 |
| **非debug** | ⚫ 黑色 | DVS传统风格 |
| **--white-bg** | ⚪ 白色 | 强制白色（任何模式） |

## 🎯 三种炫光位置模式

| 命令 | 位置 | 移动 | 用途 |
|------|------|------|------|
| `--flare-position center` | 画面中心 | 20px | 中心炫光测试 ⭐推荐 |
| `--flare-position upper` | 上1/3区域 | 60px | 路灯场景 (默认) |
| `--flare-position random` | 全画面随机 | 100px | 多样化测试 |

## 🎲 炫光类型分布 (测试模式)

- **~50%**: 简单眩光 (Glare_with_shimmer) - 明亮光斑
- **~50%**: 完整炫光 (Compound_Flare) - 复杂光学效果

## 📋 常用命令

```bash
# 中心位置，20个序列，带debug
python main.py --test --flare-position center --num-sequences 20 --debug

# 上方位置（路灯），10个序列
python main.py --test --flare-position upper --num-sequences 10

# 随机位置，50个序列，无debug
python main.py --test --flare-position random --num-sequences 50

# 只运行Step 1 (生成炫光事件)
python main.py --test --step 1 --debug

# 只运行Step 2 (事件合成)
python main.py --test --step 2 --debug
```

## 📊 输出目录

```
output/test/
├── flare_events/                      # Step 1: 炫光事件
├── light_source_events/               # Step 1: 光源事件
├── background_with_light_events/      # Step 2: 背景+光源
├── background_with_flare_events/      # Step 2: 背景+炫光
└── debug/                             # Debug可视化
    ├── flare_generation/
    └── event_composition/
```

## 🔍 验证工具

```bash
# 验证中心位置修复
python verify_center_fix.py

# 验证随机炫光源
python verify_random_flare_source.py

# 测试偏移逻辑
python test_offset_logic.py
```

## 📖 详细文档

- `CENTER_POSITION_FIX.md` - 中心位置修复详解
- `RANDOM_FLARE_SOURCE_FIX.md` - 随机炫光源修解
- `FIXES_SUMMARY.md` - 完整修复总结

## ⚡ 性能预期

- **初始化**: 30-90秒 (缓存10962张图片路径)
- **Step 1**: 3-5分钟/序列 (DVS仿真+GLSL反射)
- **Step 2**: 10-30秒/序列 (事件合成)
- **20序列总时间**: 约60-120分钟

## 🎯 预期结果

### Center模式
- ✅ 炫光位置: (320±64, 240±48)
- ✅ 移动距离: ≤20px
- ✅ 垂直偏移: 0 (无强制向上)

### Upper模式
- ✅ 炫光位置: (0-640, 0-200)
- ✅ 移动距离: ≤60px
- ✅ 垂直偏移: -200 (强制向上)

### Random模式
- ✅ 炫光位置: (0-640, 0-480)
- ✅ 移动距离: ≤100px
- ✅ 垂直偏移: -100 (轻微向上)

## 🐛 故障排除

### 问题: 初始化很慢
**原因**: 正在缓存10962张图片路径
**解决**: 等待30-90秒，这是正常的

### 问题: 生成速度慢
**原因**: DVS物理仿真 + GLSL GPU渲染
**解决**: 正常现象，可以减少 `--num-sequences` 数量

### 问题: 炫光不在中心
**原因**: 未使用 `--flare-position center`
**解决**: 添加参数或检查代码修复

### 问题: 只有简单眩光
**原因**: 未应用随机炫光源修复
**解决**: 检查 `src/flare_synthesis.py` line 149-168

## 📝 版本信息

- **Python**: 3.10.18
- **CUDA**: 支持
- **GPU**: NVIDIA GeForce RTX 4060 Laptop GPU
- **环境**: event_flare (miniconda3)
- **修复日期**: 2025-11-06

## 🔗 相关链接

- 环境激活: `source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare`
- Flare7K数据集: `/mnt/e/2025/physical_deflare/Datasets/Flare7Kpp/Flare7Kpp`
- DSEC背景: `data/bg_events/*.h5`
