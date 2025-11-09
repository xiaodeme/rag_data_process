#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档分割脚本
用于将CSCO非小细胞肺癌诊疗指南文档按照指定规则分割成多个小文件
"""

import os
import re
from typing import List, Dict, Tuple, Optional


def create_output_directory(output_dir: str) -> None:
    """
    创建输出目录
    :param output_dir: 输出目录路径
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"创建输出目录: {output_dir}")


def read_document(doc_path: str) -> str:
    """
    读取文档内容
    :param doc_path: 文档路径
    :return: 文档内容
    """
    try:
        with open(doc_path, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"成功读取文档: {doc_path}")
        return content
    except Exception as e:
        print(f"读取文档失败: {e}")
        raise


def extract_basic_info(content: str) -> Tuple[str, str]:
    """
    提取基本信息部分
    :param content: 文档内容
    :return: (基本信息内容, 剩余内容)
    """
    start_pattern = r'^# 中国临床肿瘤学会（CSCO）'
    end_pattern = r'^# 更新要点'
    
    start_match = re.search(start_pattern, content, re.MULTILINE)
    end_match = re.search(end_pattern, content, re.MULTILINE)
    
    if not start_match or not end_match:
        raise ValueError("未找到基本信息的起始或结束标记")
    
    start_pos = start_match.start()
    end_pos = end_match.start()  # 使用start()而不是end()，不包含"# 更新要点"这一行
    
    basic_info = content[start_pos:end_pos].strip()
    remaining_content = content[end_pos:]
    
    return basic_info, remaining_content


def extract_update_points(content: str) -> Tuple[str, str]:
    """
    提取更新要点部分
    :param content: 文档内容
    :return: (更新要点内容, 剩余内容)
    """
    start_pattern = r'^# 更新要点'
    end_pattern = r'\* 所有诊疗表格中未标注证据类别均为 1A 类。'
    
    start_match = re.search(start_pattern, content, re.MULTILINE)
    end_match = re.search(end_pattern, content, re.DOTALL)
    
    if not start_match or not end_match:
        raise ValueError("未找到更新要点的起始或结束标记")
    
    start_pos = start_match.start()
    end_pos = end_match.end()
    
    update_points = content[start_pos:end_pos]
    remaining_content = content[end_pos:]
    
    return update_points, remaining_content


def normalize_title(title: str) -> str:
    """
    标准化标题，用于匹配同名章节
    :param title: 原始标题
    :return: 标准化后的标题
    """
    # 移除（续）标记
    title = re.sub(r'（续）|\(续\)', '', title)
    # 移除首尾空白
    title = title.strip()
    return title


def extract_summary_chapters(content: str, summary_chapters: List[Dict]) -> Dict[str, str]:
    """
    提取1概要章节的子章节
    :param content: 文档内容
    :param summary_chapters: 概要章节配置列表，每个元素包含name和page
    :return: 文件名映射到章节内容的字典
    """
    chapters_content = {}
    
    # 找到"1 概要"章节的范围
    summary_start_pattern = r'^# 1 概要'
    summary_end_pattern = r'^# 2 影像和分期诊断'
    
    summary_start_match = re.search(summary_start_pattern, content, re.MULTILINE)
    summary_end_match = re.search(summary_end_pattern, content, re.MULTILINE)
    
    if not summary_start_match:
        raise ValueError("未找到'1 概要'章节")
    
    summary_start = summary_start_match.start()
    summary_end = summary_end_match.start() if summary_end_match else len(content)
    summary_content = content[summary_start:summary_end]
    
    # 找到所有子章节的位置（包括原章节和续章节）
    chapter_positions = []
    for i, chapter_config in enumerate(summary_chapters):
        chapter_name = chapter_config['name']
        # 构建匹配模式：精确匹配章节标题
        escaped_name = re.escape(chapter_name)
        pattern = f'^# {escaped_name}$'
        
        # 查找原章节（允许标题后有一个空格）
        pattern_with_space = f'^# {escaped_name}\\s*$'
        match = re.search(pattern_with_space, summary_content, re.MULTILINE)
        if match:
            chapter_positions.append((match.start(), i, chapter_name, False))
        
        # 查找续章节
        continued_pattern = f'^# {escaped_name}\\s*（续）'
        continued_match = re.search(continued_pattern, summary_content, re.MULTILINE)
        if continued_match:
            chapter_positions.append((continued_match.start(), i, chapter_name, True))
    
    # 按位置排序
    chapter_positions.sort()
    
    # 提取每个章节的内容
    processed_configs = set()  # 记录已处理的配置索引
    
    for idx, (start_pos, config_idx, chapter_name, is_continued) in enumerate(chapter_positions):
        config = summary_chapters[config_idx]
        file_name = config['file_name']
        
        # 如果这个配置已经处理过，跳过（续章节会在后面合并）
        if config_idx in processed_configs and not is_continued:
            continue
        
        # 如果是续章节，需要合并到原章节，跳过单独处理
        if is_continued:
            # 续章节会在原章节处理时一起提取，这里跳过
            processed_configs.add(config_idx)
            continue
        
        # 原章节处理
        # 确定章节结束位置
        if idx < len(chapter_positions) - 1:
            next_pos, next_config_idx, next_chapter_name, next_is_continued = chapter_positions[idx + 1]
            # 如果下一个是同一个章节的续章节，需要包含续章节
            if next_config_idx == config_idx and next_is_continued:
                # 查找续章节的结束位置（续章节之后的下一个不同章节）
                if idx + 1 < len(chapter_positions) - 1:
                    # 查找下一个不同章节的位置
                    for j in range(idx + 2, len(chapter_positions)):
                        next_next_pos, next_next_config_idx, _, _ = chapter_positions[j]
                        if next_next_config_idx != config_idx:
                            end_pos = next_next_pos
                            break
                    else:
                        # 没有找到下一个不同章节，到文档末尾
                        end_pos = len(summary_content)
                else:
                    end_pos = len(summary_content)
            elif next_config_idx != config_idx:
                # 下一个是不同的章节
                end_pos = next_pos
            else:
                end_pos = next_pos
        else:
            end_pos = len(summary_content)
        
        # 提取章节内容
        chapter_content = summary_content[start_pos:end_pos].strip()
        
        # 保存章节内容
        if config.get('has_continued', False):
            # 有续章节的章节，保存完整内容（包括续章节）
            # 确保包含原章节和续章节的完整内容
            chapters_content[file_name] = chapter_content
        else:
            # 普通章节，直接保存
            chapters_content[file_name] = chapter_content
        processed_configs.add(config_idx)
    
    return chapters_content


def extract_main_chapters(content: str, chapter_configs: List[Dict]) -> Dict[str, str]:
    """
    提取2-7章节的内容
    :param content: 文档内容
    :param chapter_configs: 章节配置列表
    :return: 文件名映射到章节内容的字典
    """
    chapters_content = {}
    
    # 构建所有章节的正则表达式模式
    chapter_patterns = {}
    for config in chapter_configs:
        chapter_num = config['number']
        # 创建章节开头的正则表达式模式
        pattern = f'^# {re.escape(chapter_num)}'
        chapter_patterns[chapter_num] = (re.compile(pattern, re.MULTILINE), config)
    
    # 找到所有章节的位置
    chapter_positions = []
    for chapter_num, (pattern, config) in chapter_patterns.items():
        match = pattern.search(content)
        if match:
            chapter_positions.append((match.start(), chapter_num, config))
    
    # 按位置排序
    chapter_positions.sort()
    
    # 提取每个章节的内容
    for i, (start_pos, chapter_num, config) in enumerate(chapter_positions):
        # 确定章节结束位置
        if i < len(chapter_positions) - 1:
            end_pos = chapter_positions[i + 1][0]
        else:
            # 最后一个章节到文档末尾
            end_pos = len(content)
        
        # 提取章节内容
        chapter_content = content[start_pos:end_pos].strip()
        # 获取对应的文件名
        file_name = config['file_name']
        chapters_content[file_name] = chapter_content
    
    return chapters_content


def remove_citations(content: str) -> Tuple[str, int]:
    """
    删除内容中的参考文献部分
    :param content: 原始内容
    :return: (清理后的内容, 删除的行数)
    """
    lines = content.split('\n')
    processed_lines = []
    in_citation_section = False
    found_references_title = False
    removed_lines = 0
    
    for line in lines:
        # 检查是否是"参考文献"标题
        if line.strip() in ['# 参考文献', '#参考文献']:
            removed_lines += 1
            in_citation_section = True
            found_references_title = True
            continue
        
        # 检查是否是引用文献行（以[数字]开头）
        if re.match(r'^\[\d+\]', line.strip()):
            removed_lines += 1
            in_citation_section = True
            continue
        
        # 如果已经找到参考文献标题或者正在处理引用文献部分
        if (found_references_title or in_citation_section):
            # 检查是否仍然是引用文献的内容
            line_strip = line.strip()
            if line_strip:
                # 常见的引用文献特征：包含期刊名称缩写、年份等
                if any(keyword in line_strip.lower() for keyword in ['j ', 'j.', 'lancet', 'n engl j med', 'cancer', 'jama', 'ann oncol']):
                    removed_lines += 1
                    continue
                # 包含卷期页码格式的也可能是引用
                if re.search(r'\d{4},\s*\d+(\s*\(\d+\))?\s*:\s*\d+', line_strip):
                    removed_lines += 1
                    continue
                # 以作者姓名格式开头的可能是引用的续行
                if re.match(r'^[A-Z][A-Za-z]*(\s+[A-Z][A-Za-z]*)?(,\s*[A-Z][A-Za-z]*(\s+[A-Z][A-Za-z]*)?)*', line_strip):
                    removed_lines += 1
                    continue
        
        # 如果当前行不是空行，且之前是引用文献部分，重置状态
        if in_citation_section and line.strip():
            # 检查这是否真的是内容而不是引用
            # 如果包含表格、标题等明显不是引用的内容，则认为引用部分结束
            if any(line.strip().startswith(prefix) for prefix in ['# ', '## ', '### ', '|', '注：']):
                in_citation_section = False
                found_references_title = False
                processed_lines.append(line)
            else:
                # 可能仍然是引用的一部分
                removed_lines += 1
                continue
        elif in_citation_section and not line.strip():
            # 跳过引用部分的空行
            removed_lines += 1
            continue
        else:
            # 正常内容，添加到处理后的行中
            processed_lines.append(line)
    
    cleaned_content = '\n'.join(processed_lines)
    return cleaned_content, removed_lines


def save_chapters(output_dir: str, chapters_content: Dict[str, str]) -> None:
    """
    保存章节内容到文件
    :param output_dir: 输出目录
    :param chapters_content: 文件名映射到章节内容的字典
    """
    total_removed_lines = 0
    for file_name, content in chapters_content.items():
        # 删除参考文献
        cleaned_content, removed_lines = remove_citations(content)
        if removed_lines > 0:
            total_removed_lines += removed_lines
            print(f"  从 {file_name} 中删除了 {removed_lines} 行参考文献")
        
        # 替换Windows系统不允许的字符
        safe_file_name = file_name.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
        file_path = os.path.join(output_dir, safe_file_name)
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(cleaned_content)
            print(f"保存文件: {file_path}")
        except Exception as e:
            print(f"保存文件失败 {file_name}: {e}")
    
    if total_removed_lines > 0:
        print(f"\n共删除 {total_removed_lines} 行参考文献")


def main():
    """
    主函数
    """
    # 配置参数
    doc_path = 'pro_data/2025_csco_nsclc_full_人工_clean.md'
    output_dir = 'pro_data_next'
    
    # 1概要章节配置
    summary_chapters = [
        {'name': '影像和分期诊断', 'file_name': '1 概要 影像和分期诊断·第7页.md', 'page': 7, 'has_continued': False},
        {'name': '病理学诊断', 'file_name': '1 概要 病理学诊断·第7页.md', 'page': 7, 'has_continued': False},
        {'name': '分子分型', 'file_name': '1 概要 分子分型·第7页.md', 'page': 7, 'has_continued': False},
        {'name': 'ⅠA、ⅠB期非小细胞肺癌的治疗', 'file_name': '1 概要 ⅠA、ⅠB期非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': False},
        {'name': 'ⅡA、ⅡB 期非小细胞肺癌的治疗', 'file_name': '1 概要 ⅡA、ⅡB期非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': False},
        {'name': '可手术ⅢA或ⅢB（T3N2M0）期非小细胞肺癌的治疗', 'file_name': '1 概要 可手术ⅢA或ⅢB（T3N2M0）期非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': True},
        {'name': '不可手术ⅢA、ⅢB、ⅢC期非小细胞肺癌的治疗', 'file_name': '1 概要 不可手术ⅢA、ⅢB、ⅢC期非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': False},
        {'name': 'EGFR突变非小细胞肺癌的治疗', 'file_name': '1 概要 EGFR突变非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': True},
        {'name': 'ALK 融合阳性非小细胞肺癌的治疗', 'file_name': '1 概要 ALK融合阳性非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': False},
        {'name': 'ROS1 融合阳性非小细胞肺癌的治疗', 'file_name': '1 概要 ROS1融合阳性非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': False},
        {'name': 'BRAF V600/NTRK/MET 14 外显子 /RET/KRAS G12C/HER-2 突变非小细胞肺癌的一线治疗', 'file_name': '1 概要 BRAF V600/NTRK/MET 14外显子/RET/KRAS G12C/HER-2突变非小细胞肺癌的一线治疗·第7页.md', 'page': 7, 'has_continued': False},
        {'name': '后线治疗', 'file_name': '1 概要 后线治疗·第7页.md', 'page': 7, 'has_continued': True},
        {'name': 'IV期无驱动基因非鳞非小细胞肺癌的治疗', 'file_name': '1 概要 IV期无驱动基因非鳞非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': True},
        {'name': 'IV期无驱动基因鳞癌的治疗', 'file_name': '1 概要 IV期无驱动基因鳞癌的治疗·第7页.md', 'page': 7, 'has_continued': True},
        {'name': 'IV期多发或孤立性转移非小细胞肺癌的治疗', 'file_name': '1 概要 IV期多发或孤立性转移非小细胞肺癌的治疗·第7页.md', 'page': 7, 'has_continued': False},
        {'name': '随访', 'file_name': '1 概要 随访·第7页.md', 'page': 7, 'has_continued': True},
    ]
    
    # 2-7章节配置
    main_chapters = [
        {'number': '2 影像和分期诊断', 'file_name': '2 影像和分期诊断·第40页.md', 'page': 40},
        {'number': '3 病理学诊断', 'file_name': '3 病理学诊断·第44页.md', 'page': 44},
        {'number': '4 分子分型', 'file_name': '4 分子分型·第51页.md', 'page': 51},
        {'number': '5.1', 'file_name': '5.1 ⅠA、ⅠB期非小细胞肺癌的治疗·第65页.md', 'page': 65},
        {'number': '5.2', 'file_name': '5.2 ⅡA、ⅡB期非小细胞肺癌的治疗·第69页.md', 'page': 69},
        {'number': '5.3', 'file_name': '5.3 可手术 III A 或 III B （T3N2M0）期非小细胞肺癌的治疗·第76页.md', 'page': 76},
        {'number': '5.4', 'file_name': '5.4 不可手术ⅢA、ⅢB、ⅢC期非小细胞肺癌的治疗·第90页.md', 'page': 90},
        {'number': '5.5.1', 'file_name': '5.5.1 EGFR突变非小细胞肺癌的治疗·第98页.md', 'page': 98},
        {'number': '5.5.2', 'file_name': '5.5.2 ALK融合阳性非小细胞肺癌的治疗·第116页.md', 'page': 116},
        {'number': '5.5.3', 'file_name': '5.5.3 ROS1融合阳性非小细胞肺癌的治疗·第125页.md', 'page': 125},
        {'number': '5.5.4', 'file_name': '5.5.4 BRAFV600/NTRK/MET14外显子/RET/KRAS G12C/HER-2突变非小细胞肺癌的治疗·第131页.md', 'page': 131},
        {'number': '5.5.5', 'file_name': '5.5.5 靶向治疗药物获批适应证（截至2025年3月）·第146页.md', 'page': 146},
        {'number': '5.5.6', 'file_name': '5.5.6 靶向药物常见不良反应及处理原则·第162页.md', 'page': 162},
        {'number': '5.6', 'file_name': '5.6 IV期无驱动基因非鳞非小细胞肺癌的治疗·第173页.md', 'page': 173},
        {'number': '5.7', 'file_name': '5.7 IV期无驱动基因肺鳞癌的治疗·第187页.md', 'page': 187},
        {'number': '5.8.1', 'file_name': '5.8.1 孤立脑或肾上腺转移非小细胞肺癌的治疗·第215页.md', 'page': 215},
        {'number': '5.8.2', 'file_name': '5.8.2 孤立性骨转移的处理·第221页.md', 'page': 221},
        {'number': '6 随访', 'file_name': '6 随访·第225页.md', 'page': 225},
        {'number': '7 附录', 'file_name': '7 附录·第233页.md', 'page': 233},
    ]
    
    print("开始处理文档分割...")
    
    # 创建输出目录
    create_output_directory(output_dir)
    
    # 读取文档内容
    content = read_document(doc_path)
    
    # 提取基本信息
    basic_info, remaining_content = extract_basic_info(content)
    
    # 提取更新要点
    update_points, main_content = extract_update_points(remaining_content)
    
    # 准备要保存的章节内容
    chapters_content = {
        '0基本信息.md': basic_info,
        '0更新要点.md': update_points
    }
    
    # 提取1概要章节
    print("\n提取1概要章节...")
    summary_chapters_content = extract_summary_chapters(main_content, summary_chapters)
    chapters_content.update(summary_chapters_content)
    
    # 提取2-7章节
    print("\n提取2-7章节...")
    main_chapters_content = extract_main_chapters(main_content, main_chapters)
    chapters_content.update(main_chapters_content)
    
    # 保存所有章节
    print(f"\n保存到 {output_dir}...")
    save_chapters(output_dir, chapters_content)
    
    print(f"\n文档分割完成！共生成 {len(chapters_content)} 个文件")


if __name__ == "__main__":
    main()
