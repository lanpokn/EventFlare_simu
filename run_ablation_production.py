#!/usr/bin/env python3
"""
消融实验完整运行脚本 - 生产版本
高效生成所有6种合成方法，无debug可视化
"""

import os
import sys
import yaml
import time
import h5py
import numpy as np

# 添加src路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from event_composer import EventComposer

def run_ablation_experiment_production():
    """运行完整的消融实验 - 生产模式"""
    print("⚡ EventMamba-FX 消融实验 - 生产模式")
    print("=" * 60)
    print("6种合成方法高效生成:")
    print("  1. simple              - 直接合并")
    print("  2. simple_timeRandom   - 直接合并+时间扰动")
    print("  3. physics_noRandom    - 整体A+无扰动")
    print("  4. physics             - 整体A+时间扰动")
    print("  5. physics_noRandom_noTen - 整体A+无扰动+无分段")
    print("  6. physics_full        - 分段A+时间扰动")
    print("=" * 60)
    
    # 加载配置
    with open('configs/config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # 配置为生产模式
    config['debug_mode'] = False  # 🔧 关闭debug，大幅提高速度
    config['composition']['generate_both_methods'] = True  # 生成所有方法
    config['composition']['merge_method'] = 'physics_full'  # 主方法
    
    print(f"\n📋 配置:")
    print(f"  主方法: {config['composition']['merge_method']}")
    print(f"  生成所有方法: {config['composition']['generate_both_methods']}")
    print(f"  Debug模式: {config['debug_mode']} (关闭以提高速度)")
    
    # 询问生成数量
    try:
        max_sequences = int(input(f"\n请输入要生成的序列数量 (建议1-551，输入0表示处理所有551个): "))
        if max_sequences < 0:
            print(f"⚠️  序列数量不能为负数，使用默认值10")
            max_sequences = 10
        elif max_sequences == 0:
            print(f"🚀 设置为处理所有可用序列 (最多551个)")
            max_sequences = None  # None表示处理所有
        elif max_sequences > 551:
            print(f"⚠️  序列数量超过最大可用数551，设置为551")
            max_sequences = 551
    except:
        max_sequences = 10
        print(f"输入无效，使用默认序列数量: {max_sequences}")
    
    # 创建合成器
    try:
        start_time = time.time()
        composer = EventComposer(config)
        
        print(f"\n✅ EventComposer创建成功:")
        print(f"  支持的方法: {list(composer.output_dirs.keys())}")
        print(f"  输出目录数量: {len(composer.output_dirs)}")
        
        # 运行消融实验
        if max_sequences is None:
            print(f"\n🚀 开始生产模式消融实验 (处理所有可用序列)...")
        else:
            print(f"\n🚀 开始生产模式消融实验 ({max_sequences}个序列)...")
        bg_files, merge_files = composer.compose_batch(max_sequences=max_sequences)
        
        total_time = time.time() - start_time
        actual_sequences = len(bg_files) // len(composer.output_dirs) if len(composer.output_dirs) > 0 else 0
        avg_time = total_time / actual_sequences if actual_sequences > 0 else 0
        
        print(f"\n✅ 生产模式消融实验完成:")
        print(f"  总处理时间: {total_time:.1f}秒")
        print(f"  实际处理序列: {actual_sequences}")
        print(f"  平均每序列: {avg_time:.1f}秒")
        print(f"  Stage1文件: {len(bg_files)}")
        print(f"  Stage2文件: {len(merge_files)}")
        
        # 生成统计报告
        generate_production_report(actual_sequences)
        
        return True
        
    except Exception as e:
        print(f"❌ 生产模式消融实验失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_production_report(expected_sequences: int):
    """生成生产模式报告"""
    print(f"\n" + "="*60)
    print(f"📈 生产模式统计报告")
    print(f"="*60)
    
    # 所有6种方法
    methods = [
        'simple', 'simple_timeRandom', 'physics_noRandom', 
        'physics', 'physics_noRandom_noTen', 'physics_full'
    ]
    
    # 统计文件生成情况
    method_stats = {}
    total_size_mb = 0
    
    print(f"\n📊 文件生成统计:")
    print("-" * 60)
    print(f"{'方法':<20} {'Stage1':<8} {'Stage2':<8} {'总计':<8} {'大小(MB)':<10}")
    print("-" * 60)
    
    for method in methods:
        stage1_dir = f"output/data/{method}_method/background_with_light_events"
        stage2_dir = f"output/data/{method}_method/background_with_flare_events"
        
        stage1_files = len([f for f in os.listdir(stage1_dir) if f.endswith('.h5')]) if os.path.exists(stage1_dir) else 0
        stage2_files = len([f for f in os.listdir(stage2_dir) if f.endswith('.h5')]) if os.path.exists(stage2_dir) else 0
        total_files = stage1_files + stage2_files
        
        # 计算文件大小
        method_size = 0
        for dir_path in [stage1_dir, stage2_dir]:
            if os.path.exists(dir_path):
                for filename in os.listdir(dir_path):
                    if filename.endswith('.h5'):
                        file_path = os.path.join(dir_path, filename)
                        method_size += os.path.getsize(file_path)
        
        method_size_mb = method_size / (1024 * 1024)
        total_size_mb += method_size_mb
        
        method_stats[method] = {
            'stage1': stage1_files,
            'stage2': stage2_files,
            'total': total_files,
            'size_mb': method_size_mb
        }
        
        status = "✅" if total_files == expected_sequences * 2 else "⚠️"
        print(f"{method:<20} {stage1_files:<8} {stage2_files:<8} {total_files:<8} {method_size_mb:<10.1f} {status}")
    
    print("-" * 60)
    total_files_all = sum(stats['total'] for stats in method_stats.values())
    expected_total = expected_sequences * 2 * len(methods)  # 每方法每序列2个文件
    completion_rate = (total_files_all / expected_total * 100) if expected_total > 0 else 0
    
    print(f"{'总计':<20} {'':<8} {'':<8} {total_files_all:<8} {total_size_mb:<10.1f} ({completion_rate:.1f}%)")
    
    # 性能统计
    print(f"\n⚡ 性能统计:")
    print(f"  • 预期文件数: {expected_total}")
    print(f"  • 实际文件数: {total_files_all}")
    print(f"  • 完成率: {completion_rate:.1f}%")
    print(f"  • 总数据量: {total_size_mb:.1f}MB")
    print(f"  • 平均文件大小: {total_size_mb/total_files_all:.1f}MB" if total_files_all > 0 else "  • 平均文件大小: N/A")
    
    # 方法对比分析 (如果有数据)
    if method_stats['simple']['total'] > 0:
        print(f"\n🔬 方法效果预览 (基于最新序列):")
        try:
            analyze_latest_sequence_events(methods)
        except Exception as e:
            print(f"  分析失败: {e}")

def analyze_latest_sequence_events(methods):
    """分析最新序列的事件数量"""
    # 找最新序列
    latest_seq_id = None
    for method in methods:
        stage2_dir = f"output/data/{method}_method/background_with_flare_events"
        if os.path.exists(stage2_dir):
            files = [f for f in os.listdir(stage2_dir) if f.endswith('.h5')]
            if files:
                latest_file = sorted(files)[-1]
                latest_seq_id = latest_file.split('_')[1]
                break
    
    if not latest_seq_id:
        print("  无法找到最新序列")
        return
    
    print(f"  分析序列: {latest_seq_id}")
    
    results = {}
    for method in methods:
        filepath = f"output/data/{method}_method/background_with_flare_events/composed_{latest_seq_id}_bg_flare.h5"
        if os.path.exists(filepath):
            try:
                with h5py.File(filepath, 'r') as f:
                    results[method] = len(f['events/t'][:])
            except:
                pass
    
    if 'simple' in results and len(results) > 1:
        baseline = results['simple']
        print(f"  基准(simple): {baseline:,} 事件")
        for method in methods[1:]:  # 跳过simple
            if method in results:
                change = (results[method] - baseline) / baseline * 100
                print(f"  {method}: {change:+.1f}% 变化")

def summarize_production_mode():
    """总结生产模式"""
    print(f"\n🏭 生产模式总结")
    print(f"="*60)
    
    print(f"\n✨ 生产模式优势:")
    print(f"  • 关闭debug可视化，提高3-5倍生成速度")
    print(f"  • 批量生成，适合大规模数据集制作")
    print(f"  • 内存优化，支持长时间稳定运行")
    
    print(f"\n📂 输出结构:")
    print(f"  output/data/")
    print(f"  ├── simple_method/")
    print(f"  ├── simple_timeRandom_method/") 
    print(f"  ├── physics_noRandom_method/")
    print(f"  ├── physics_method/")
    print(f"  ├── physics_noRandom_noTen_method/")
    print(f"  └── physics_full_method/")
    print(f"       ├── background_with_light_events/    # Stage1: 干净场景")
    print(f"       └── background_with_flare_events/    # Stage2: 炫光污染场景")

if __name__ == "__main__":
    success = run_ablation_experiment_production()
    if success:
        summarize_production_mode()
        print(f"\n🎉 生产模式消融实验完成!")
        print(f"\n🔧 后续使用:")
        print(f"  • 训练数据: 使用各方法的Stage2(炫光污染场景)")  
        print(f"  • 标签数据: 使用各方法的Stage1(干净场景)")
        print(f"  • 消融分析: 对比不同方法的事件筛选效果")
    else:
        print(f"\n💥 生产模式消融实验失败!")
        sys.exit(1)