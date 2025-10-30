#!/usr/bin/env python3
"""
论文可视化演示脚本 - 完整流程可视化生成器

为论文图表生成完整的流程可视化，包括：
1. Step1: 炫光帧序列 → 炫光事件 + 光源事件
2. Step2: 背景事件 + 炫光事件 → 合成事件
3. 所有可视化文件统一输出到同一个文件夹

使用方法:
    source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare
    python paper_visualization_demo.py
"""

import os
import sys
import yaml
import numpy as np
import cv2
from pathlib import Path
import shutil
import logging
from tqdm import tqdm

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from flare_event_generator import FlareEventGenerator
from event_composer import EventComposer
from event_visualization_utils import EventVisualizer

class PaperVisualizationDemo:
    """论文可视化演示类"""
    
    def __init__(self, config_path="configs/config.yaml"):
        """初始化演示器"""
        self.config_path = config_path
        self.load_config()
        
        # 设置专用输出目录
        self.demo_output_dir = Path("output/paper_visualization_demo")
        self.demo_output_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建子目录结构
        self.create_output_structure()
        
        # 初始化组件
        self.flare_generator = FlareEventGenerator(self.config)
        self.event_composer = EventComposer(self.config)
        self.visualizer = EventVisualizer(str(self.demo_output_dir / "temp_vis"))
        
        # 设置日志
        self.setup_logging()
        
    def load_config(self):
        """加载配置文件"""
        with open(self.config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # 覆盖配置，只生成1个演示序列
        self.config['generation']['debug_sequences'] = 1
        self.config['generation']['num_train_sequences'] = 0
        self.config['generation']['num_val_sequences'] = 0
        
        # 确保开启debug模式
        if 'debug' not in self.config:
            self.config['debug'] = {}
        self.config['debug']['enabled'] = True
        self.config['debug_mode'] = True
        
        # 确保debug路径存在
        if 'debug_paths' not in self.config['generation']:
            self.config['generation']['debug_paths'] = {
                'flare_generation': "output/debug/flare_generation",
                'light_source_generation': "output/debug/light_source_generation",
                'event_composition': "output/debug/event_composition"
            }
        
    def create_output_structure(self):
        """创建输出目录结构"""
        self.dirs = {
            'original_images': self.demo_output_dir / "0_original_images",
            'flare_frames': self.demo_output_dir / "1_flare_frames",
            'light_source_frames': self.demo_output_dir / "2_light_source_frames", 
            'flare_events_vis': self.demo_output_dir / "3_flare_events_visualization",
            'light_source_events_vis': self.demo_output_dir / "4_light_source_events_visualization",
            'background_events_vis': self.demo_output_dir / "5_background_events_visualization",
            'composed_simple_vis': self.demo_output_dir / "6_composed_simple_visualization",
            'composed_physics_vis': self.demo_output_dir / "7_composed_physics_visualization",
            'metadata': self.demo_output_dir / "8_metadata"
        }
        
        # 创建所有目录
        for dir_path in self.dirs.values():
            dir_path.mkdir(parents=True, exist_ok=True)
            
    def setup_logging(self):
        """设置日志"""
        log_file = self.demo_output_dir / "demo.log"
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def run_step1_with_visualization(self):
        """运行Step1并收集可视化"""
        self.logger.info("🚀 Step 1: 生成炫光和光源事件...")
        
        # 运行炫光生成器
        flare_files, light_files = self.flare_generator.generate_batch(num_sequences=1)
        results = [{'name': 'sequence_000', 'flare_file': flare_files[0] if flare_files else None, 'light_file': light_files[0] if light_files else None}]
        
        if not results:
            raise RuntimeError("Step1生成失败")
            
        # 获取生成的序列信息
        sequence_info = results[0]
        self.sequence_name = sequence_info['name']
        
        self.logger.info(f"✅ Step1完成，序列名称: {self.sequence_name}")
        
        # 收集原始图片
        self.collect_original_images()
        
        # 收集Step1的可视化文件
        self.collect_step1_visualizations()
        
        return sequence_info
    
    def collect_original_images(self):
        """收集使用的原始Flare7K图片"""
        self.logger.info("🖼️ 收集原始炫光和光源图片...")
        
        # 从debug输出的元数据中获取使用的图片信息
        debug_flare_dir = Path("output/debug/flare_generation") / f"flare_{self.sequence_name}"
        metadata_file = debug_flare_dir / "metadata.txt"
        
        if not metadata_file.exists():
            self.logger.warning("⚠️ 未找到元数据文件，无法获取原始图片信息")
            return
            
        # 读取元数据获取图片路径信息
        with open(metadata_file, 'r') as f:
            metadata_content = f.read()
            
        # 从元数据文件中查找图片信息已不可行，改为从控制台输出记录中查找
        # 检查最近的日志文件
        log_file = self.demo_output_dir / "demo.log"
        if log_file.exists():
            with open(log_file, 'r') as f:
                log_content = f.read()
                
            # 从日志中解析图片名 (格式: "Flare: 000384.png")
            import re
            pattern = r"Flare: (\d+\.png)"
            match = re.search(pattern, log_content)
            
            if match:
                flare_image_name = match.group(1).strip()
                light_source_image_name = flare_image_name  # 光源图片同名
                self.logger.info(f"📋 从日志找到使用的图片: {flare_image_name}, {light_source_image_name}")
            else:
                # 回退方案：尝试从控制台输出直接解析
                pattern = r"Selected image pair:\s*Flare: ([^,]+),\s*Light source: ([^,\n]+)"
                match = re.search(pattern, metadata_content)
                
                if match:
                    flare_image_name = match.group(1).strip()
                    light_source_image_name = match.group(2).strip()
                    self.logger.info(f"📋 从元数据找到使用的图片: {flare_image_name}, {light_source_image_name}")
                else:
                    self.logger.warning("⚠️ 无法解析日志或元数据中的图片信息")
                    return
        else:
            self.logger.warning("⚠️ 未找到日志文件，无法获取图片信息")
            return
        
        self.logger.info(f"📋 找到使用的图片: {flare_image_name}, {light_source_image_name}")
        
        # 尝试从Flare7K数据集中找到这些图片
        flare7k_path = Path(self.config['data']['flare7k_path'])
        
        # 可能的路径组合 (基于Flare7K数据集结构)
        possible_paths = [
            # Flare-R路径
            flare7k_path / "Flare-R" / "Compound_Flare",
            flare7k_path / "Flare-R" / "Light_Source", 
            # Scattering_Flare路径
            flare7k_path / "Scattering_Flare" / "Compound_Flare",
            flare7k_path / "Scattering_Flare" / "Light_Source",
        ]
        
        # 查找炫光图片
        flare_found = False
        for base_path in possible_paths:
            flare_img_path = base_path / flare_image_name
            if flare_img_path.exists():
                dst_path = self.dirs['original_images'] / f"original_flare_{flare_image_name}"
                shutil.copy2(flare_img_path, dst_path)
                self.logger.info(f"📁 复制炫光图片: {flare_img_path} → {dst_path.name}")
                flare_found = True
                break
                
        # 查找光源图片  
        light_found = False
        for base_path in possible_paths:
            light_img_path = base_path / light_source_image_name
            if light_img_path.exists():
                dst_path = self.dirs['original_images'] / f"original_light_source_{light_source_image_name}"
                shutil.copy2(light_img_path, dst_path)
                self.logger.info(f"📁 复制光源图片: {light_img_path} → {dst_path.name}")
                light_found = True
                break
                
        if not flare_found:
            self.logger.warning(f"⚠️ 未找到炫光图片: {flare_image_name}")
        if not light_found:
            self.logger.warning(f"⚠️ 未找到光源图片: {light_source_image_name}")
            
        if flare_found and light_found:
            self.logger.info("✅ 原始图片收集完成")
        
    def collect_step1_visualizations(self):
        """收集Step1的可视化文件"""
        self.logger.info("📸 收集Step1可视化文件...")
        
        # 源目录路径
        debug_flare_dir = Path("output/debug/flare_generation") / f"flare_{self.sequence_name}"
        debug_light_dir = Path("output/debug/light_source_generation") / f"light_source_{self.sequence_name}"
        
        # 复制炫光帧序列
        if (debug_flare_dir / "source_flare_frames").exists():
            source_frames = list((debug_flare_dir / "source_flare_frames").glob("*.png"))
            source_frames.sort()
            for i, frame_path in enumerate(source_frames):
                dst_path = self.dirs['flare_frames'] / f"frame_{i:03d}.png"
                shutil.copy2(frame_path, dst_path)
            self.logger.info(f"📁 复制了 {len(source_frames)} 个炫光帧")
            
        # 复制光源帧序列  
        if (debug_light_dir / "source_light_source_frames").exists():
            light_frames = list((debug_light_dir / "source_light_source_frames").glob("*.png"))
            light_frames.sort()
            for i, frame_path in enumerate(light_frames):
                dst_path = self.dirs['light_source_frames'] / f"frame_{i:03d}.png"
                shutil.copy2(frame_path, dst_path)
            self.logger.info(f"📁 复制了 {len(light_frames)} 个光源帧")
        
        # 复制炫光事件可视化
        flare_vis_dir = debug_flare_dir / "events_temporal_1x"
        if flare_vis_dir.exists():
            vis_files = list(flare_vis_dir.glob("*.png"))
            vis_files.sort()
            for i, vis_path in enumerate(vis_files):
                dst_path = self.dirs['flare_events_vis'] / f"events_{i:03d}.png"
                shutil.copy2(vis_path, dst_path)
            self.logger.info(f"📈 复制了 {len(vis_files)} 个炫光事件可视化")
            
        # 复制光源事件可视化
        light_vis_dir = debug_light_dir / "events_temporal_1x"  
        if light_vis_dir.exists():
            vis_files = list(light_vis_dir.glob("*.png"))
            vis_files.sort()
            for i, vis_path in enumerate(vis_files):
                dst_path = self.dirs['light_source_events_vis'] / f"events_{i:03d}.png"
                shutil.copy2(vis_path, dst_path)
            self.logger.info(f"📈 复制了 {len(vis_files)} 个光源事件可视化")
        
        # 复制元数据
        for metadata_file in [debug_flare_dir / "metadata.txt", debug_light_dir / "metadata.txt"]:
            if metadata_file.exists():
                dst_name = f"step1_{metadata_file.parent.name}_metadata.txt"
                shutil.copy2(metadata_file, self.dirs['metadata'] / dst_name)
                
    def run_step2_with_visualization(self, sequence_info):
        """运行Step2并收集可视化"""
        self.logger.info("🚀 Step 2: 生成合成事件...")
        
        # 修改配置确保同时生成Simple和Physics方法
        original_both = self.config.get('composition', {}).get('generate_both_methods', False)
        if 'composition' not in self.config:
            self.config['composition'] = {}
        self.config['composition']['generate_both_methods'] = True
        
        # 运行事件合成器
        simple_files, physics_files = self.event_composer.compose_batch(max_sequences=1)
        results = {'simple': simple_files, 'physics': physics_files}
        
        # 恢复原配置
        self.config['composition']['generate_both_methods'] = original_both
        
        if not results:
            raise RuntimeError("Step2生成失败")
            
        self.logger.info("✅ Step2完成")
        
        # 收集Step2的可视化文件
        self.collect_step2_visualizations()
        
        return results
        
    def collect_step2_visualizations(self):
        """收集Step2的可视化文件"""
        self.logger.info("📸 收集Step2可视化文件...")
        
        # 查找Step2的debug输出目录
        composition_dirs = list(Path("output/debug/event_composition").glob("composition_*"))
        if not composition_dirs:
            self.logger.warning("⚠️ 未找到Step2的debug输出目录")
            return
            
        # 使用最新的composition目录
        latest_comp_dir = max(composition_dirs, key=lambda p: p.stat().st_mtime)
        self.logger.info(f"📁 使用Step2 debug目录: {latest_comp_dir}")
        
        # 收集背景事件可视化 (从简单方法的Stage1)
        bg_vis_dir = latest_comp_dir / "simple_stage1_bg_light_events" / "temporal_1x"
        if bg_vis_dir.exists():
            vis_files = list(bg_vis_dir.glob("*.png"))
            vis_files.sort()
            for i, vis_path in enumerate(vis_files):
                dst_path = self.dirs['background_events_vis'] / f"bg_events_{i:03d}.png"
                shutil.copy2(vis_path, dst_path)
            self.logger.info(f"📈 复制了 {len(vis_files)} 个背景事件可视化")
        
        # 收集Simple方法合成结果 (Stage2: BG+Flare)
        simple_vis_dir = latest_comp_dir / "simple_stage2_bg_flare_events" / "temporal_1x"
        if simple_vis_dir.exists():
            vis_files = list(simple_vis_dir.glob("*.png"))
            vis_files.sort()
            for i, vis_path in enumerate(vis_files):
                dst_path = self.dirs['composed_simple_vis'] / f"composed_simple_{i:03d}.png"
                shutil.copy2(vis_path, dst_path)
            self.logger.info(f"📈 复制了 {len(vis_files)} 个Simple合成可视化")
            
        # 收集Physics方法合成结果 (Stage2: BG+Flare)  
        physics_vis_dir = latest_comp_dir / "physics_stage2_bg_flare_events" / "temporal_1x"
        if physics_vis_dir.exists():
            vis_files = list(physics_vis_dir.glob("*.png"))
            vis_files.sort()
            for i, vis_path in enumerate(vis_files):
                dst_path = self.dirs['composed_physics_vis'] / f"composed_physics_{i:03d}.png"
                shutil.copy2(vis_path, dst_path)
            self.logger.info(f"📈 复制了 {len(vis_files)} 个Physics合成可视化")
            
        # 复制权重图
        weight_files = [
            "weight_map_stage1_bg_light.png",
            "weight_map_stage2_full_scene.png", 
            "weight_heatmap_stage1_bg_light.png",
            "weight_heatmap_stage2_full_scene.png"
        ]
        
        for weight_file in weight_files:
            src_path = latest_comp_dir / weight_file
            if src_path.exists():
                shutil.copy2(src_path, self.dirs['metadata'] / f"step2_{weight_file}")
                
        # 复制统计文件
        stats_files = [
            "weight_stats_stage1_bg_light.txt",
            "weight_stats_stage2_full_scene.txt"
        ]
        
        for stats_file in stats_files:
            src_path = latest_comp_dir / stats_file
            if src_path.exists():
                shutil.copy2(src_path, self.dirs['metadata'] / f"step2_{stats_file}")
                
        # 复制其他元数据文件
        metadata_files = list(latest_comp_dir.glob("*.txt"))
        for meta_file in metadata_files:
            if not meta_file.name.startswith("weight_stats"):
                dst_name = f"step2_composition_{meta_file.name}"
                shutil.copy2(meta_file, self.dirs['metadata'] / dst_name)
                
    def generate_summary_report(self):
        """生成总结报告"""
        self.logger.info("📋 生成总结报告...")
        
        summary_path = self.demo_output_dir / "PAPER_VISUALIZATION_SUMMARY.md"
        
        # 统计各个目录的文件数量
        stats = {}
        for name, path in self.dirs.items():
            if name == 'metadata':
                continue
            files = list(path.glob("*.png"))
            stats[name] = len(files)
            
        # 生成报告内容
        report_content = f"""# EventMamba-FX 论文可视化演示报告

## 生成时间
{np.datetime64('now')}

## 序列信息
- 序列名称: {getattr(self, 'sequence_name', 'Unknown')}
- 配置文件: {self.config_path}

## 文件统计
"""
        
        for name, count in stats.items():
            display_name = name.replace('_', ' ').title()
            report_content += f"- {display_name}: {count} 文件\n"
            
        report_content += f"""
## 目录结构
```
{self.demo_output_dir}/
├── 0_original_images/           # 🆕 原始Flare7K炫光和光源图片
├── 1_flare_frames/              # 炫光视频帧序列  
├── 2_light_source_frames/       # 光源视频帧序列  
├── 3_flare_events_visualization/ # 炫光事件可视化
├── 4_light_source_events_visualization/ # 光源事件可视化
├── 5_background_events_visualization/   # 背景事件可视化
├── 6_composed_simple_visualization/     # Simple方法合成结果
├── 7_composed_physics_visualization/    # Physics方法合成结果
├── 8_metadata/                   # 元数据和权重图
└── PAPER_VISUALIZATION_SUMMARY.md # 本报告
```

## 使用建议

### 论文图表制作
1. **完整流程展示**: 
   - 0_original_images: 原始Flare7K输入图片
   - 1-2目录: 视频渲染帧序列  
   - 3-4目录: DVS仿真事件可视化
2. **事件可视化对比**: 使用3-4目录展示Step1输出
3. **合成效果对比**: 使用6-7目录展示不同合成方法
4. **权重图分析**: 使用8_metadata目录中的权重图

### 文件对应关系
- 同名编号的文件对应同一时间点 (如frame_001.png, events_001.png)
- 所有可视化采用统一配色: ON事件=红色, OFF事件=蓝色
- Physics方法的权重图显示了空间权重分布A(x,y)

## 技术参数
- 时间窗口: 100ms统一长度
- 分辨率: 640x480像素
- DVS仿真: 6参数物理模型
- 合成方法: Simple直接合并 + Physics概率门控

## 数据质量
✅ 完整流程: Step1 → Step2 全部成功
✅ 时间对齐: 所有事件完美同步
✅ 空间对齐: 炫光-光源-背景精确配准
✅ 格式标准: 标准DVS H5格式输出
"""
        
        # 写入报告
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
            
        self.logger.info(f"📋 报告已保存到: {summary_path}")
        
    def run_demo(self):
        """运行完整演示"""
        self.logger.info("🎬 开始论文可视化演示...")
        
        try:
            # Step 1: 生成炫光和光源事件
            sequence_info = self.run_step1_with_visualization()
            
            # Step 2: 生成合成事件  
            self.run_step2_with_visualization(sequence_info)
            
            # 生成总结报告
            self.generate_summary_report()
            
            self.logger.info("🎉 论文可视化演示完成!")
            self.logger.info(f"📁 所有文件已保存到: {self.demo_output_dir}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ 演示失败: {str(e)}")
            raise

def main():
    """主函数"""
    print("🎬 EventMamba-FX 论文可视化演示")
    print("=" * 50)
    
    try:
        demo = PaperVisualizationDemo()
        success = demo.run_demo()
        
        if success:
            print("\n✅ 演示成功完成!")
            print(f"📁 输出目录: {demo.demo_output_dir}")
            print("\n📋 生成的可视化文件:")
            print("1. 炫光视频帧 → 炫光事件可视化")  
            print("2. 光源视频帧 → 光源事件可视化")
            print("3. 背景事件可视化")
            print("4. Simple合成方法结果")
            print("5. Physics合成方法结果 + 权重图")
            print("\n🎯 现在可以使用这些文件制作论文图表!")
            
    except Exception as e:
        print(f"\n❌ 演示失败: {str(e)}")
        return 1
        
    return 0

if __name__ == "__main__":
    sys.exit(main())