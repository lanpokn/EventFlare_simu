#!/usr/bin/env python3
"""
Real Flare Events Extraction Tool

从真实DSEC炫光数据中提取100ms随机时间窗口，输出标准DVS H5格式，
并提供完整的事件可视化，用于展示去炫光算法在真实场景下的效果。

Features:
- 从data/flare_events/中随机提取100ms时间窗口
- 时间戳归一化到从0开始
- 输出标准DVS H5格式 (/events/t,x,y,p)
- 复用debug可视化工具，生成事件密度图和时域分析
- 文件命名包含炫光来源和开始时间信息

Usage:
    python extract_real_flare_samples.py --num_samples 10 --debug
"""

import os
import sys
import h5py
import hdf5plugin  # Required for DSEC compressed H5 files
import numpy as np
import random
import argparse
import glob
import cv2
from datetime import datetime
from typing import List, Tuple, Dict, Optional
from pathlib import Path

# 添加src路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from event_visualization_utils import EventVisualizer


class RealFlareExtractor:
    """真实炫光数据提取工具"""
    
    def __init__(self, flare_data_dir: str = "data/flare_events", 
                 output_dir: str = "output/real_flare_samples",
                 resolution: Tuple[int, int] = (640, 480)):
        """
        Args:
            flare_data_dir: 真实炫光数据目录
            output_dir: 输出目录
            resolution: DVS分辨率 (width, height)
        """
        self.flare_data_dir = flare_data_dir
        self.output_dir = output_dir
        self.resolution = resolution
        self.width, self.height = resolution
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(os.path.join(output_dir, "h5_files"), exist_ok=True)
        os.makedirs(os.path.join(output_dir, "visualizations"), exist_ok=True)
        
        # 查找所有可用的炫光H5文件
        self.flare_files = self._find_flare_files()
        print(f"Found {len(self.flare_files)} real flare data files")
        
        if len(self.flare_files) == 0:
            raise ValueError(f"No H5 files found in {flare_data_dir}")
    
    def _find_flare_files(self) -> List[str]:
        """查找所有炫光H5文件"""
        pattern = os.path.join(self.flare_data_dir, "*.h5")
        files = glob.glob(pattern)
        return sorted(files)
    
    def _load_flare_metadata(self, file_path: str) -> Dict:
        """加载H5文件元数据，不加载完整数据"""
        try:
            with h5py.File(file_path, 'r') as f:
                # 检查文件格式
                if 'events' in f:
                    # 标准DVS格式
                    t_min = f['events/t'][0] if len(f['events/t']) > 0 else 0
                    t_max = f['events/t'][-1] if len(f['events/t']) > 0 else 0
                    num_events = len(f['events/t'])
                    format_type = "standard_dvs"
                else:
                    # 检查其他可能的格式
                    print(f"Unknown format in {file_path}, keys: {list(f.keys())}")
                    return None
                
                # 计算可用的100ms窗口数量
                duration_us = t_max - t_min
                duration_ms = duration_us / 1000
                max_windows = max(1, int(duration_ms // 100))  # 100ms窗口
                
                return {
                    'file_path': file_path,
                    'filename': os.path.basename(file_path),
                    'format_type': format_type,
                    't_min': t_min,
                    't_max': t_max,
                    'num_events': num_events,
                    'duration_ms': duration_ms,
                    'max_100ms_windows': max_windows
                }
                
        except Exception as e:
            print(f"Error loading metadata from {file_path}: {e}")
            return None
    
    def _extract_time_window_by_index(self, file_path: str, window_duration_us: int = 100000) -> Optional[np.ndarray]:
        """
        🚀 新方法：通过随机起始索引提取100ms事件窗口（避免searchsorted）
        
        Args:
            file_path: H5文件路径
            window_duration_us: 窗口长度（微秒，默认100ms）
            
        Returns:
            事件数组 [N, 4] 格式 [t, x, y, p] (DVS标准格式)
        """
        try:
            with h5py.File(file_path, 'r') as f:
                total_events = len(f['events/t'])
                print(f"    🔍 文件总事件数: {total_events:,}")
                
                # 随机选择起始索引（留足够空间给100ms窗口）
                # 保守估计：假设平均每100ms有100万事件，预留200万事件的缓冲
                safety_buffer = min(2_000_000, total_events // 10)
                max_start_idx = total_events - safety_buffer
                
                if max_start_idx <= 0:
                    print(f"    ⚠️ 文件太小，无法安全提取100ms窗口")
                    return None
                
                start_idx = random.randint(0, max_start_idx)
                print(f"    🎲 随机起始索引: {start_idx}")
                
                # 分批读取，寻找100ms窗口的结束位置
                batch_size = 100_000  # 每次读取10万事件的时间戳
                current_idx = start_idx
                
                # 读取起始时间戳
                start_time = f['events/t'][start_idx]
                target_end_time = start_time + window_duration_us
                print(f"    ⏰ 起始时间: {start_time}μs, 目标结束时间: {target_end_time}μs")
                
                # 保存起始时间用于后续使用
                self._last_random_start_time = start_time
                
                # 逐批查找结束位置
                end_idx = None
                while current_idx < total_events:
                    # 计算当前批次的结束位置
                    batch_end = min(current_idx + batch_size, total_events)
                    
                    # 读取当前批次的时间戳
                    t_batch = f['events/t'][current_idx:batch_end]
                    
                    # 查找第一个超过目标时间的位置
                    over_target = t_batch >= target_end_time
                    if np.any(over_target):
                        # 找到结束位置
                        local_end_idx = np.argmax(over_target)
                        end_idx = current_idx + local_end_idx
                        break
                    
                    # 继续下一批
                    current_idx = batch_end
                
                # 如果没找到结束位置，使用文件末尾
                if end_idx is None:
                    end_idx = total_events
                
                print(f"    📊 提取范围: {start_idx} - {end_idx} ({end_idx - start_idx:,} 事件)")
                
                # 提取实际数据
                t = f['events/t'][start_idx:end_idx]
                x = f['events/x'][start_idx:end_idx]
                y = f['events/y'][start_idx:end_idx]
                p = f['events/p'][start_idx:end_idx]
                
                # 检查实际时间跨度
                actual_duration = t[-1] - t[0]
                print(f"    ✅ 实际时间跨度: {actual_duration/1000:.1f}ms")
                
                # 时间戳归一化到从0开始
                t_normalized = t - t[0]
                
                # 数据类型转换
                t_normalized = t_normalized.astype(np.int64)
                x = x.astype(np.uint16)
                y = y.astype(np.uint16)
                p = p.astype(np.int8)
                
                # 确保极性为 {1, -1} 格式
                p = np.where(p > 0, 1, -1).astype(np.int8)
                
                # 返回DVS标准格式 [t, x, y, p]
                events = np.column_stack([t_normalized, x, y, p])
                
                return events
                
        except Exception as e:
            print(f"❌ Error extracting by index from {file_path}: {e}")
            return None
    
    def _save_events_h5(self, events: np.ndarray, output_path: str, 
                       metadata: Optional[Dict] = None):
        """保存事件为标准DVS H5格式"""
        try:
            with h5py.File(output_path, 'w') as f:
                # 标准DVS格式: /events/t,x,y,p
                f.create_dataset('events/t', data=events[:, 0].astype(np.int64))
                f.create_dataset('events/x', data=events[:, 1].astype(np.uint16))
                f.create_dataset('events/y', data=events[:, 2].astype(np.uint16))
                f.create_dataset('events/p', data=events[:, 3].astype(np.int8))
                
                # 添加元数据
                if metadata:
                    for key, value in metadata.items():
                        f.attrs[key] = value
                
                print(f"✅ Saved {len(events)} events to {output_path}")
                
        except Exception as e:
            print(f"❌ Error saving H5 file {output_path}: {e}")
    
    def _convert_to_project_format(self, events_dvs: np.ndarray) -> np.ndarray:
        """
        转换DVS格式到项目格式用于可视化
        DVS: [t, x, y, p] -> Project: [x, y, t, p]
        """
        if len(events_dvs) == 0:
            return np.empty((0, 4))
            
        return np.column_stack([
            events_dvs[:, 1],  # x
            events_dvs[:, 2],  # y  
            events_dvs[:, 0],  # t
            events_dvs[:, 3]   # p
        ])
    
    def extract_sample(self, num_samples: int = 10, enable_debug: bool = True) -> List[Dict]:
        """
        提取指定数量的真实炫光样本
        
        Args:
            num_samples: 提取样本数量
            enable_debug: 是否启用Debug可视化
            
        Returns:
            提取结果列表
        """
        results = []
        
        print(f"\n🎯 Starting extraction of {num_samples} real flare samples")
        print("=" * 60)
        
        for sample_idx in range(num_samples):
            print(f"\n📊 Processing Sample {sample_idx + 1}/{num_samples}")
            
            # 随机选择文件
            file_path = random.choice(self.flare_files)
            metadata = self._load_flare_metadata(file_path)
            
            if not metadata:
                print(f"❌ Failed to load metadata from {file_path}")
                continue
            
            filename = metadata['filename']
            print(f"📁 Source file: {filename}")
            print(f"🕐 File duration: {metadata['duration_ms']:.1f}ms")
            print(f"📈 Total events: {metadata['num_events']:,}")
            print(f"🎲 Available 100ms windows: {metadata['max_100ms_windows']}")
            
            if metadata['max_100ms_windows'] < 1:
                print(f"⚠️ File too short for 100ms extraction, skipping")
                continue
            
            # 🚀 使用新的基于索引的提取方法
            events_dvs = self._extract_time_window_by_index(file_path, 100000)
            
            if events_dvs is None or len(events_dvs) == 0:
                print(f"❌ No events extracted from time window")
                continue
            
            # 获取随机起始时间
            random_start_time = self._last_random_start_time
            print(f"✅ Extracted {len(events_dvs):,} events from 100ms window")
            print(f"🕐 Random start time: {random_start_time}μs ({random_start_time/1000:.1f}ms)")
            
            # 生成输出文件名（使用随机起始时间）
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            source_name = os.path.splitext(filename)[0]
            start_time_ms = int(random_start_time / 1000)
            
            output_filename = f"real_flare_{source_name}_t{start_time_ms}ms_{timestamp}.h5"
            output_path = os.path.join(self.output_dir, "h5_files", output_filename)
            
            # 保存H5文件
            sample_metadata = {
                'source_file': filename,
                'start_time_us': random_start_time,
                'extraction_method': 'random_index_based',
                'duration_us': 100000,
                'extraction_time': timestamp,
                'num_events': len(events_dvs),
                'resolution_width': self.width,
                'resolution_height': self.height
            }
            
            self._save_events_h5(events_dvs, output_path, sample_metadata)
            
            # 🎨 强制生成可视化（无论是否启用debug）
            print(f"🎨 Generating visualization...")
            
            # 转换为项目格式用于可视化
            events_project = self._convert_to_project_format(events_dvs)
            
            # 确保可视化目录存在
            viz_dir = os.path.join(self.output_dir, "visualizations")
            os.makedirs(viz_dir, exist_ok=True)
            
            # 创建可视化子目录（使用随机起始时间命名）
            viz_subdir = os.path.join(viz_dir, f"{source_name}_t{start_time_ms}ms")
            os.makedirs(viz_subdir, exist_ok=True)
            
            # 生成必需的可视化
            try:
                # 1. 生成事件密度图（整体概览）
                self._generate_event_density_image(events_project, viz_subdir)
                
                # 2. 生成时域分析图（暂时禁用以避免内存问题）
                # if enable_debug:
                #     self._generate_temporal_analysis(events_project, viz_subdir)
                
                # 3. 生成统计分析
                self._analyze_events_statistics(events_project, viz_subdir, sample_idx)
                
                print(f"  ✅ Visualization saved to: {viz_subdir}")
                
            except Exception as e:
                print(f"⚠️ Visualization failed: {e}")
                # 即使可视化失败，也要继续处理，但提供警告
                
            # 保存元数据文件（无论可视化是否成功）
            metadata_path = os.path.join(viz_subdir, "metadata.txt")
            with open(metadata_path, 'w') as f:
                    f.write(f"Real Flare Sample Metadata\n")
                    f.write(f"="*30 + "\n")
                    f.write(f"Sample Index: {sample_idx}\n")
                    f.write(f"Source File: {filename}\n")
                    f.write(f"Start Time: {random_start_time}μs ({random_start_time/1000:.1f}ms)\n")
                    f.write(f"Duration: 100ms\n")
                    f.write(f"Events Count: {len(events_dvs):,}\n")
                    f.write(f"Event Density: {len(events_dvs)/100:.1f} events/ms\n")
                    f.write(f"Resolution: {self.width}x{self.height}\n")
                    f.write(f"Time Range: {events_dvs[:, 0].min()}μs - {events_dvs[:, 0].max()}μs\n")
                    f.write(f"X Range: {events_dvs[:, 1].min()} - {events_dvs[:, 1].max()}\n")
                    f.write(f"Y Range: {events_dvs[:, 2].min()} - {events_dvs[:, 2].max()}\n")
                    
                    # 极性统计
                    pos_count = np.sum(events_dvs[:, 3] == 1)
                    neg_count = np.sum(events_dvs[:, 3] == -1)
                    f.write(f"Positive Events: {pos_count:,} ({pos_count/len(events_dvs)*100:.1f}%)\n")
                    f.write(f"Negative Events: {neg_count:,} ({neg_count/len(events_dvs)*100:.1f}%)\n")
                    f.write(f"Extraction Time: {timestamp}\n")
            
            # 记录结果
            result = {
                'sample_idx': sample_idx,
                'source_file': filename,
                'start_time_us': random_start_time,
                'num_events': len(events_dvs),
                'output_file': output_filename,
                'success': True
            }
            results.append(result)
            
            print(f"✅ Sample {sample_idx + 1} completed successfully")
        
        print(f"\n🎉 Extraction completed! Generated {len(results)} samples")
        print(f"📁 H5 files saved to: {os.path.join(self.output_dir, 'h5_files')}")
        if enable_debug:
            print(f"🎨 Visualizations saved to: {os.path.join(self.output_dir, 'visualizations')}")
        
        return results
    
    def _analyze_events_statistics(self, events: np.ndarray, output_dir: str, sample_idx: int):
        """
        生成事件统计分析
        
        Args:
            events: 事件数组 [N, 4] 项目格式 [x, y, t, p]
            output_dir: 输出目录
            sample_idx: 样本索引
        """
        if len(events) == 0:
            return
            
        # 基础统计
        x_coords = events[:, 0]
        y_coords = events[:, 1]
        timestamps = events[:, 2]
        polarities = events[:, 3]
        
        # 计算统计量
        stats = {
            'total_events': len(events),
            'pos_events': np.sum(polarities > 0),
            'neg_events': np.sum(polarities < 0),
            'x_range': (x_coords.min(), x_coords.max()),
            'y_range': (y_coords.min(), y_coords.max()),
            't_range': (timestamps.min(), timestamps.max()),
            'duration_ms': (timestamps.max() - timestamps.min()) / 1000,
            'event_rate': len(events) / ((timestamps.max() - timestamps.min()) / 1000000),  # events/sec
        }
        
        # 保存统计文件
        stats_path = os.path.join(output_dir, "event_statistics.txt")
        with open(stats_path, 'w') as f:
            f.write("Event Statistics Analysis\n")
            f.write("=" * 30 + "\n\n")
            f.write(f"Total Events: {stats['total_events']:,}\n")
            f.write(f"Positive Events: {stats['pos_events']:,} ({stats['pos_events']/stats['total_events']*100:.1f}%)\n")
            f.write(f"Negative Events: {stats['neg_events']:,} ({stats['neg_events']/stats['total_events']*100:.1f}%)\n")
            f.write(f"X Range: {stats['x_range'][0]} - {stats['x_range'][1]}\n")
            f.write(f"Y Range: {stats['y_range'][0]} - {stats['y_range'][1]}\n")
            f.write(f"Time Range: {stats['t_range'][0]:.0f}μs - {stats['t_range'][1]:.0f}μs\n")
            f.write(f"Duration: {stats['duration_ms']:.1f}ms\n")
            f.write(f"Event Rate: {stats['event_rate']:.0f} events/sec\n")
        
        print(f"  📊 Statistics saved: {stats['total_events']:,} events, {stats['event_rate']:.0f} events/sec")
        
    def _generate_event_density_image(self, events: np.ndarray, output_dir: str):
        """
        生成事件密度图（整体概览）- 内存优化版本
        
        Args:
            events: 事件数组 [N, 4] 项目格式 [x, y, t, p]
            output_dir: 输出目录
        """
        if len(events) == 0:
            return
            
        # 🚀 内存优化：如果事件过多，进行采样
        max_events_to_plot = 1000000  # 最多绘制100万个事件（修复内存bug后增加）
        
        if len(events) > max_events_to_plot:
            print(f"    📊 Sampling {max_events_to_plot:,} events from {len(events):,} total (memory optimization)")
            # 🚀 高效随机采样：使用shuffle + slice代替np.random.choice
            indices = np.arange(len(events))
            np.random.shuffle(indices)
            sample_indices = indices[:max_events_to_plot]
            events_to_plot = events[sample_indices]
        else:
            events_to_plot = events
        
        # 创建事件密度图
        density_img = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        
        # 分别处理正负极性事件
        pos_events = events_to_plot[events_to_plot[:, 3] > 0]
        neg_events = events_to_plot[events_to_plot[:, 3] < 0]
        
        print(f"    📍 Plotting {len(pos_events):,} positive and {len(neg_events):,} negative events")
        
        # 绘制负极性事件（蓝色）
        if len(neg_events) > 0:
            neg_x = neg_events[:, 0].astype(int)
            neg_y = neg_events[:, 1].astype(int)
            
            # 边界检查
            valid_neg = (neg_x >= 0) & (neg_x < self.width) & (neg_y >= 0) & (neg_y < self.height)
            if np.any(valid_neg):
                neg_x_valid = neg_x[valid_neg]
                neg_y_valid = neg_y[valid_neg]
                density_img[neg_y_valid, neg_x_valid, 2] = 255  # 蓝色通道
        
        # 绘制正极性事件（红色） 
        if len(pos_events) > 0:
            pos_x = pos_events[:, 0].astype(int)
            pos_y = pos_events[:, 1].astype(int)
            
            # 边界检查
            valid_pos = (pos_x >= 0) & (pos_x < self.width) & (pos_y >= 0) & (pos_y < self.height)
            if np.any(valid_pos):
                pos_x_valid = pos_x[valid_pos]
                pos_y_valid = pos_y[valid_pos]
                density_img[pos_y_valid, pos_x_valid, 0] = 255  # 红色通道
        
        # 保存密度图
        density_path = os.path.join(output_dir, "event_density_overview.png")
        cv2.imwrite(density_path, density_img)
        
        # 生成带标注的版本
        annotated_img = density_img.copy()
        
        # 添加文字标注（显示原始数量而非采样后的数量）
        font = cv2.FONT_HERSHEY_SIMPLEX
        original_pos = len(events[events[:, 3] > 0])
        original_neg = len(events[events[:, 3] < 0])
        cv2.putText(annotated_img, f"Events: {len(events):,}", (10, 30), font, 0.8, (255, 255, 255), 2)
        cv2.putText(annotated_img, f"Pos: {original_pos:,} (Red)", (10, 60), font, 0.6, (0, 0, 255), 1)
        cv2.putText(annotated_img, f"Neg: {original_neg:,} (Blue)", (10, 85), font, 0.6, (255, 0, 0), 1)
        cv2.putText(annotated_img, f"Duration: 100ms", (10, 110), font, 0.6, (255, 255, 255), 1)
        
        # 如果进行了采样，添加采样说明
        if len(events) > max_events_to_plot:
            cv2.putText(annotated_img, f"Sampled: {len(events_to_plot):,} shown", (10, 135), font, 0.5, (255, 255, 0), 1)
        
        # 保存带标注的版本
        annotated_path = os.path.join(output_dir, "event_density_annotated.png")
        cv2.imwrite(annotated_path, annotated_img)
        
        print(f"    🖼️ Density images saved: overview + annotated")
    
    def _generate_temporal_analysis(self, events: np.ndarray, output_dir: str):
        """
        生成时域分析图（事件随时间变化）
        
        Args:
            events: 事件数组 [N, 4] 项目格式 [x, y, t, p]
            output_dir: 输出目录
        """
        if len(events) == 0:
            return
            
        # 创建时域分析子目录
        temporal_dir = os.path.join(output_dir, "temporal_analysis")
        os.makedirs(temporal_dir, exist_ok=True)
        
        # 时间分段，生成5个时间段的可视化
        timestamps = events[:, 2]
        t_min, t_max = timestamps.min(), timestamps.max()
        duration = t_max - t_min
        
        # 分成3个时间段以减少内存使用
        num_segments = 3
        segment_duration = duration / num_segments
        
        print(f"    📹 Generating {num_segments} temporal segments ({segment_duration/1000:.1f}ms each)")
        
        # 内存优化：每个时间段最多处理10万个事件
        max_events_per_segment = 100000
        
        for seg_idx in range(num_segments):
            seg_start = t_min + seg_idx * segment_duration
            seg_end = seg_start + segment_duration
            
            # 过滤当前时间段的事件
            mask = (timestamps >= seg_start) & (timestamps < seg_end)
            seg_events = events[mask]
            
            if len(seg_events) == 0:
                continue
                
            # 内存优化：采样事件
            if len(seg_events) > max_events_per_segment:
                # 🚀 高效随机采样
                indices = np.arange(len(seg_events))
                np.random.shuffle(indices)
                sample_indices = indices[:max_events_per_segment]
                seg_events_to_plot = seg_events[sample_indices]
            else:
                seg_events_to_plot = seg_events
                
            # 创建该时间段的密度图
            seg_img = np.zeros((self.height, self.width, 3), dtype=np.uint8)
            
            # 分别处理正负极性（使用采样后的数据）
            pos_seg = seg_events_to_plot[seg_events_to_plot[:, 3] > 0]
            neg_seg = seg_events_to_plot[seg_events_to_plot[:, 3] < 0]
            
            # 绘制负极性（蓝色）
            if len(neg_seg) > 0:
                neg_x = neg_seg[:, 0].astype(int)
                neg_y = neg_seg[:, 1].astype(int)
                valid = (neg_x >= 0) & (neg_x < self.width) & (neg_y >= 0) & (neg_y < self.height)
                seg_img[neg_y[valid], neg_x[valid], 2] = 255
            
            # 绘制正极性（红色）
            if len(pos_seg) > 0:
                pos_x = pos_seg[:, 0].astype(int)
                pos_y = pos_seg[:, 1].astype(int)
                valid = (pos_x >= 0) & (pos_x < self.width) & (pos_y >= 0) & (pos_y < self.height)
                seg_img[pos_y[valid], pos_x[valid], 0] = 255
            
            # 添加时间段信息
            font = cv2.FONT_HERSHEY_SIMPLEX
            time_text = f"Segment {seg_idx+1}/5: {seg_start/1000:.1f}-{seg_end/1000:.1f}ms"
            cv2.putText(seg_img, time_text, (10, 30), font, 0.7, (255, 255, 255), 2)
            cv2.putText(seg_img, f"Events: {len(seg_events):,}", (10, 60), font, 0.6, (255, 255, 255), 1)
            
            # 保存时间段图
            seg_path = os.path.join(temporal_dir, f"segment_{seg_idx+1:02d}.png")
            cv2.imwrite(seg_path, seg_img)
        
        print(f"    ⏱️ Temporal analysis saved to: temporal_analysis/")

    def _visualize_events_temporal(self, events: np.ndarray, output_dir: str, 
                                 time_factor: float, sample_idx: int):
        """
        生成时域事件可视化
        
        Args:
            events: 事件数组 [N, 4] 项目格式 [x, y, t, p]
            output_dir: 输出目录
            time_factor: 时间倍数
            sample_idx: 样本索引
        """
        if len(events) == 0:
            return
            
        # 计算时间窗口
        base_window_us = 10000  # 10ms基础窗口
        window_us = int(base_window_us * time_factor)
        
        t_min = events[:, 2].min()
        t_max = events[:, 2].max()
        duration = t_max - t_min
        
        # 计算帧数，最多30帧
        num_frames = min(30, max(1, int(duration / window_us)))
        
        print(f"  📹 Creating {num_frames} frames with {time_factor}x temporal resolution")
        
        for frame_idx in range(num_frames):
            frame_start = t_min + frame_idx * window_us
            frame_end = frame_start + window_us
            
            # 过滤当前时间窗口的事件
            mask = (events[:, 2] >= frame_start) & (events[:, 2] < frame_end)
            frame_events = events[mask]
            
            if len(frame_events) == 0:
                continue
            
            # 创建事件密度图
            img = np.zeros((self.height, self.width, 3), dtype=np.uint8)
            
            # 绘制事件
            for event in frame_events:
                x, y, t, p = event
                x, y = int(x), int(y)
                
                if 0 <= x < self.width and 0 <= y < self.height:
                    if p > 0:
                        img[y, x] = [255, 0, 0]  # 红色 - 正极性
                    else:
                        img[y, x] = [0, 0, 255]  # 蓝色 - 负极性
            
            # 保存帧
            frame_path = os.path.join(output_dir, f"events_{frame_idx:03d}.png")
            cv2.imwrite(frame_path, img)
    
    def analyze_available_data(self):
        """分析可用的炫光数据"""
        print(f"\n📊 Analyzing available flare data in {self.flare_data_dir}")
        print("=" * 60)
        
        total_events = 0
        total_duration = 0
        total_windows = 0
        
        for i, file_path in enumerate(self.flare_files):
            metadata = self._load_flare_metadata(file_path)
            if not metadata:
                continue
                
            print(f"\n📁 File {i+1}: {metadata['filename']}")
            print(f"   📈 Events: {metadata['num_events']:,}")
            print(f"   🕐 Duration: {metadata['duration_ms']:.1f}ms")
            print(f"   🎲 100ms windows: {metadata['max_100ms_windows']}")
            
            total_events += metadata['num_events']
            total_duration += metadata['duration_ms']
            total_windows += metadata['max_100ms_windows']
        
        print(f"\n📊 Summary:")
        print(f"   📁 Total files: {len(self.flare_files)}")
        print(f"   📈 Total events: {total_events:,}")
        print(f"   🕐 Total duration: {total_duration:.1f}ms")
        print(f"   🎲 Total 100ms windows available: {total_windows}")


def main():
    parser = argparse.ArgumentParser(description='Extract real flare event samples')
    parser.add_argument('--num_samples', type=int, default=5, 
                      help='Number of samples to extract (default: 5)')
    parser.add_argument('--data_dir', type=str, default='data/flare_events',
                      help='Directory containing real flare data (default: data/flare_events)')
    parser.add_argument('--output_dir', type=str, default='output/real_flare_samples',
                      help='Output directory (default: output/real_flare_samples)')
    parser.add_argument('--debug', action='store_true',
                      help='Enable debug visualizations')
    parser.add_argument('--analyze', action='store_true',
                      help='Only analyze available data without extraction')
    parser.add_argument('--resolution', type=str, default='640x480',
                      help='DVS resolution in format WIDTHxHEIGHT (default: 640x480)')
    
    args = parser.parse_args()
    
    # 解析分辨率
    try:
        width, height = map(int, args.resolution.split('x'))
        resolution = (width, height)
    except:
        print(f"❌ Invalid resolution format: {args.resolution}. Use WIDTHxHEIGHT")
        return
    
    try:
        # 初始化提取器
        extractor = RealFlareExtractor(
            flare_data_dir=args.data_dir,
            output_dir=args.output_dir,
            resolution=resolution
        )
        
        if args.analyze:
            # 只分析数据
            extractor.analyze_available_data()
        else:
            # 提取样本
            results = extractor.extract_sample(
                num_samples=args.num_samples,
                enable_debug=args.debug
            )
            
            # 总结
            successful = sum(1 for r in results if r['success'])
            print(f"\n🎉 Extraction Summary:")
            print(f"   ✅ Successful: {successful}/{args.num_samples}")
            print(f"   📁 Output: {args.output_dir}")
            
            if args.debug:
                print(f"   🎨 Visualizations enabled")
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return


if __name__ == "__main__":
    main()