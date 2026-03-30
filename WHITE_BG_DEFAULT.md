# White Background Default in Debug Mode

## 修改内容 (2025-11-06)

**变更**: Debug模式下可视化默认使用白色背景（原为黑色）

**修改文件**: `main.py` (line 194-206)

## 新的默认行为

| 模式 | 默认背景色 | 说明 |
|------|----------|------|
| **Debug模式** | 白色 | 论文友好，深色事件点清晰可见 |
| **非Debug模式** | 黑色 | DVS传统风格 |
| **--white-bg强制** | 白色 | 任何模式下都可强制使用白色 |

## 代码修改

**修改前** (旧逻辑):
```python
if args.white_bg:
    config['visualization_background'] = 'white'
else:
    config['visualization_background'] = 'black'  # 所有模式默认黑色
```

**修改后** (新逻辑):
```python
if args.white_bg:
    # 显式指定白色背景
    config['visualization_background'] = 'white'
elif args.debug:
    # Debug模式默认白色背景 (新增)
    config['visualization_background'] = 'white'
else:
    # 非debug模式默认黑色背景
    config['visualization_background'] = 'black'
```

## 使用示例

### 自动默认行为

```bash
# Debug模式 → 自动白色背景
python main.py --debug
python main.py --test --debug
python main.py --test --flare-position center --num-sequences 20 --debug

# 非Debug模式 → 自动黑色背景
python main.py
python main.py --test
```

### 强制覆盖

```bash
# 强制白色背景（任何模式）
python main.py --white-bg
python main.py --test --white-bg

# Debug模式 + 显式指定白色（效果相同）
python main.py --debug --white-bg
```

## 输出消息

### Debug模式（白色背景）
```
🔍 Debug mode enabled - visualizations will be saved
🎨 Visualization background: white (debug mode default, paper-friendly)
```

### 非Debug模式（黑色背景）
```
(无可视化消息，因为没有生成debug输出)
```

### 强制白色背景
```
🎨 Visualization background: white (explicitly set)
```

## 设计原因

### 为什么Debug默认白色？

1. **论文制图友好**
   - 白色背景适合论文插图
   - 深色事件点在白纸上打印清晰

2. **可视化清晰度**
   - ON事件（红色/深色）在白背景上更醒目
   - OFF事件（蓝色/深色）在白背景上清晰可见

3. **减少参数输入**
   - Debug模式主要用于论文/分析
   - 自动使用白色背景，无需每次添加 `--white-bg`

### DVS传统黑色背景保留

- 非Debug模式保持传统DVS风格
- 实时预览/数据查看时符合习惯
- 不影响非可视化的数据处理流程

## 验证测试

```bash
# 运行自动测试
python test_white_bg_default.py

# 预期输出
# ✅ Debug mode → white background (default)
# ✅ Non-debug mode → black background (default)
# ✅ --white-bg flag → always white (override)
```

## 相关文件

- `main.py` - 主要修改文件 (line 194-206)
- `configs/config.yaml` - 配置说明更新 (line 44-46)
- `test_white_bg_default.py` - 验证测试脚本

## 兼容性

- ✅ 完全向后兼容
- ✅ 旧的 `--white-bg` 参数仍然有效
- ✅ 非Debug模式行为不变（黑色背景）
- ✅ 现有脚本无需修改

## 相关组件

以下组件会自动应用新的默认背景色：

1. **FlareEventGenerator** (`src/flare_event_generator.py`)
   - 炫光事件可视化
   - 光源事件可视化

2. **EventComposer** (`src/event_composer.py`)
   - 背景事件可视化
   - 合成事件可视化
   - 权重图可视化

3. **EventVisualizer** (`src/event_visualization_utils.py`)
   - 事件密度图
   - 时间序列可视化

## 修复日期

2025-11-06

## 修复状态

✅ **完全实现** - Debug模式默认白色背景
