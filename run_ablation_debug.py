#!/usr/bin/env python3
"""
消融实验完整运行脚本 - Debug版本
生成所有6种合成方法的完整对比和可视化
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

def run_ablation_experiment_debug():
    """运行完整的消融实验 - Debug模式"""
    print("🔬 EventMamba-FX 消融实验 - Debug模式")
    print("=" * 60)
    print("6种合成方法完整对比:")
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
    
    # 配置为debug模式
    config['debug_mode'] = True
    config['composition']['generate_both_methods'] = True  # 生成所有方法
    config['composition']['merge_method'] = 'physics_full'  # 主方法
    
    print(f"\n📋 配置:")
    print(f"  主方法: {config['composition']['merge_method']}")
    print(f"  生成所有方法: {config['composition']['generate_both_methods']}")
    print(f"  Debug模式: {config['debug_mode']}")
    
    # 创建合成器
    try:
        start_time = time.time()
        composer = EventComposer(config)
        
        print(f"\n✅ EventComposer创建成功:")
        print(f"  支持的方法: {list(composer.output_dirs.keys())}")
        print(f"  输出目录数量: {len(composer.output_dirs)}")
        
        # 运行消融实验
        print(f"\n🚀 开始消融实验...")
        bg_files, merge_files = composer.compose_batch(max_sequences=1)  # debug模式只处理1个序列
        
        total_time = time.time() - start_time
        print(f"\n✅ 消融实验完成:")
        print(f"  处理时间: {total_time:.1f}秒")
        print(f"  Stage1文件: {len(bg_files)}")
        print(f"  Stage2文件: {len(merge_files)}")
        
        # 分析结果
        analyze_ablation_results()
        
        return True
        
    except Exception as e:
        print(f"❌ 消融实验失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def analyze_ablation_results():
    """分析消融实验结果"""
    print(f"\n" + "="*60)
    print(f"📊 消融实验结果分析")
    print(f"="*60)
    
    # 所有6种方法
    methods = [
        'simple', 'simple_timeRandom', 'physics_noRandom', 
        'physics', 'physics_noRandom_noTen', 'physics_full'
    ]
    
    # 分析最新序列的结果
    results = {}
    latest_seq_id = None
    
    print(f"\n📁 数据文件分析:")
    for method in methods:
        method_dir = f"output/data/{method}_method/background_with_flare_events"
        if os.path.exists(method_dir):
            files = [f for f in os.listdir(method_dir) if f.endswith('.h5')]
            if files:
                latest_file = sorted(files)[-1]
                seq_id = latest_file.split('_')[1]  # 提取序列ID
                if latest_seq_id is None:
                    latest_seq_id = seq_id
                
                filepath = os.path.join(method_dir, latest_file)
                try:
                    with h5py.File(filepath, 'r') as f:
                        num_events = len(f['events/t'][:])
                        results[method] = {
                            'events': num_events,
                            'file': latest_file
                        }
                        print(f"  {method:<20}: {num_events:>10,} 事件 ({latest_file})")
                except Exception as e:
                    print(f"  {method:<20}: ERROR - {e}")
            else:
                print(f"  {method:<20}: 无文件")
        else:
            print(f"  {method:<20}: 目录不存在")
    
    # 对比分析
    if 'simple' in results and len(results) > 1:
        baseline = results['simple']['events']
        print(f"\n📈 相对于Simple方法的变化:")
        print("-" * 60)
        print(f"{'方法':<20} {'事件数':<12} {'变化率':<10} {'筛选事件数':<12}")
        print("-" * 60)
        
        for method in methods:
            if method in results:
                events = results[method]['events']
                change = (events - baseline) / baseline * 100
                reduction = baseline - events
                
                if method == 'simple':
                    print(f"{method:<20} {events:<12,} {'baseline':<10} {'-':<12}")
                else:
                    status = "🎯" if change < 0 else "⚠️" if change > 0 else "="
                    print(f"{method:<20} {events:<12,} {change:>+7.1f}% {status} {reduction:>+10,}")
    
    # Debug可视化分析
    debug_dir = "output/debug/event_composition"
    if os.path.exists(debug_dir):
        compositions = [d for d in os.listdir(debug_dir) if d.startswith('composition_')]
        if compositions:
            latest_comp = sorted(compositions)[-1]
            comp_dir = os.path.join(debug_dir, latest_comp)
            
            print(f"\n🎨 Debug可视化分析:")
            print(f"  最新合成: {latest_comp}")
            
            # 统计可视化文件
            viz_files = [f for f in os.listdir(comp_dir) if f.endswith('.png')]
            method_viz = {}
            for f in viz_files:
                for method in methods:
                    if method in f:
                        method_viz[method] = method_viz.get(method, 0) + 1
                        break
            
            for method, count in method_viz.items():
                print(f"    {method:<20}: {count} 个可视化文件")

def summarize_ablation_experiment():
    """总结消融实验"""
    print(f"\n🎊 消融实验总结")
    print(f"="*60)
    
    print(f"\n🔬 实验设计:")
    print(f"  • 6种合成方法的完整排列组合")
    print(f"  • 控制变量: 合并方式(直接/物理) + 时间扰动(有/无) + 分段(有/无)")
    print(f"  • 输出格式: 标准DVS H5文件")
    
    print(f"\n📁 生成文件:")
    methods_count = 0
    total_files = 0
    for method in ['simple', 'simple_timeRandom', 'physics_noRandom', 'physics', 'physics_noRandom_noTen', 'physics_full']:
        method_dir = f"output/data/{method}_method"
        if os.path.exists(method_dir):
            methods_count += 1
            stage1_files = len([f for f in os.listdir(f"{method_dir}/background_with_light_events") if f.endswith('.h5')])
            stage2_files = len([f for f in os.listdir(f"{method_dir}/background_with_flare_events") if f.endswith('.h5')])
            total_files += stage1_files + stage2_files
    
    print(f"  • 成功生成方法数: {methods_count}/6")
    print(f"  • 总计H5文件数: {total_files}")
    
    print(f"\n🎯 消融实验意义:")
    print(f"  • simple vs simple_timeRandom: 验证时间扰动效果")
    print(f"  • physics_noRandom vs physics: 验证时间扰动在物理方法中的作用")
    print(f"  • physics vs physics_full: 验证时变权重图的价值")
    print(f"  • 所有physics*方法: 验证概率门控的筛选效果")

if __name__ == "__main__":
    success = run_ablation_experiment_debug()
    if success:
        summarize_ablation_experiment()
        print(f"\n🎉 消融实验Debug版本完成!")
        print(f"\n📋 使用建议:")
        print(f"  • 查看数据: output/data/{{method}}_method/")
        print(f"  • 查看可视化: output/debug/event_composition/")
        print(f"  • 对比分析: 使用上述结果数据进行论文图表制作")
    else:
        print(f"\n💥 消融实验失败!")
        sys.exit(1)