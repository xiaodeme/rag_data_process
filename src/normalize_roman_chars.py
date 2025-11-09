#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一罗马字符为全角格式
将文档中所有半角罗马字符（I、II、III、IV、V等）转换为全角罗马字符（Ⅰ、Ⅱ、Ⅲ、Ⅳ、Ⅴ等）
但排除不应转换的情况（如英文单词、技术术语等）
"""

import re
from typing import List, Tuple


def is_in_skip_context(text: str, pos: int, roman: str) -> bool:
    """
    检查是否在不应转换的上下文中
    
    :param text: 完整文本
    :param pos: 罗马字符在文本中的位置
    :param roman: 要转换的罗马字符
    :return: 如果应该跳过返回True
    """
    # 获取上下文（前后各30个字符）
    context_start = max(0, pos - 30)
    context_end = min(len(text), pos + len(roman) + 30)
    context = text[context_start:context_end]
    relative_pos = pos - context_start
    
    # 1. 检查是否在英文单词/缩写中
    # 检查前面是否有字母（说明是单词的一部分）
    if pos > 0 and text[pos-1].isalpha():
        return True
    
    # 检查后面是否有字母（说明是单词的一部分）
    if pos + len(roman) < len(text) and text[pos + len(roman)].isalpha():
        return True
    
    # 2. 检查是否在技术术语中
    skip_patterns = [
        # PD-L1、PD-1相关
        r'PD-L?1',
        r'PD-1',
        # 免疫组化指标
        r'TTF-1',
        r'P40',
        r'CK[0-9]',
        r'Ki-[0-9]',
        r'IC≥',
        r'TC≥',
        r'TPS≥',
        # 基因突变编号
        r'BRAF\s*V[0-9]',
        r'KRAS\s*G[0-9]',
        r'EGFR\s*T[0-9]',
        # 研究名称
        r'IMpower',
        r'KEYNOTE',
        # 技术术语
        r'VMAT',
        r'IGRT',
        r'IHC',
        r'FISH',
        r'NGS',
        r'PET/CT',
        r'4D-CT',
        r'Ventana',
        r'ISBN',
        r'RT-PCR',
        # 外显子编号
        r'EGFR[0-9]',
        r'[0-9]+外显子',
        # 引用编号
        r'\[[0-9]',
        # 图书分类号
        r'^I\.\s*R[0-9]',
    ]
    
    for pattern in skip_patterns:
        if re.search(pattern, context, re.IGNORECASE):
            return True
    
    # 3. 检查是否在引用编号中 [1]、[2]等
    if pos > 0 and text[pos-1] == '[':
        # 检查后面是否有]
        if pos + len(roman) < len(text):
            # 检查是否是 [数字] 格式
            remaining = text[pos:pos+len(roman)+5]
            if re.match(r'^[IVX]+[0-9]*\]', remaining):
                # 如果后面是]，可能是引用编号的一部分，但通常引用编号是阿拉伯数字
                # 这里更可能是罗马数字，所以不跳过
                pass
            elif text[pos + len(roman)] == ']':
                # 如果直接是]，可能是引用编号，跳过
                return True
    
    # 4. 检查是否在图书分类号中 I. R734.2-62
    if pos > 0 and text[pos-1] == '.':
        # 检查后面是否有空格和R[0-9]
        if pos + len(roman) + 5 < len(text):
            following = text[pos + len(roman):pos + len(roman) + 10]
            if re.match(r'^\s+R[0-9]', following):
                return True
    
    return False


def convert_roman_in_specific_contexts(content: str) -> str:
    """
    在特定上下文中转换罗马字符（最精确的方法）
    优先处理明确的模式
    """
    result = content
    
    # 1. 转换"X级推荐"格式
    # 使用负向前瞻确保不在PD-L1等上下文中
    result = re.sub(r'(?<!PD-)(?<!P)(?<!T)(?<!K)(?<!C)(?<!I)(?<!Mpower)\bI级推荐\b(?!L)', 'Ⅰ级推荐', result)
    result = re.sub(r'(?<!PD-)(?<!P)(?<!T)(?<!K)(?<!C)(?<!I)(?<!Mpower)\bII级推荐\b(?!L)', 'Ⅱ级推荐', result)
    result = re.sub(r'(?<!PD-)(?<!P)(?<!T)(?<!K)(?<!C)(?<!I)(?<!Mpower)\bIII级推荐\b(?!L)', 'Ⅲ级推荐', result)
    
    # 2. 转换"X期"格式（分期）
    result = re.sub(r'\bIA期\b', 'ⅠA期', result)
    result = re.sub(r'\bIB期\b', 'ⅠB期', result)
    result = re.sub(r'\bIIA期\b', 'ⅡA期', result)
    result = re.sub(r'\bIIB期\b', 'ⅡB期', result)
    result = re.sub(r'\bIIIA期\b', 'ⅢA期', result)
    result = re.sub(r'\bIIIB期\b', 'ⅢB期', result)
    result = re.sub(r'\bIIIC期\b', 'ⅢC期', result)
    result = re.sub(r'\bIV期\b(?!期)', 'Ⅳ期', result)  # 确保不是IV期期
    
    # 3. 转换"作为X级推荐"格式（包括带空格的，\s*可以匹配0个或多个空格）
    result = re.sub(r'作为\s*I\s*级推荐', '作为Ⅰ级推荐', result)
    result = re.sub(r'作为\s*II\s*级推荐', '作为Ⅱ级推荐', result)
    result = re.sub(r'作为\s*III\s*级推荐', '作为Ⅲ级推荐', result)
    
    # 4. 转换"X~Y期"格式（包括表格中的内容）
    # 先处理带NSCLC的（更具体）
    result = re.sub(r'I~III期NSCLC', 'Ⅰ~Ⅲ期NSCLC', result)
    result = re.sub(r'II~III期NSCLC', 'Ⅱ~Ⅲ期NSCLC', result)
    # 再处理通用的
    result = re.sub(r'\bI~III期\b', 'Ⅰ~Ⅲ期', result)
    result = re.sub(r'\bII~III期\b', 'Ⅱ~Ⅲ期', result)
    result = re.sub(r'\bI~II期\b', 'Ⅰ~Ⅱ期', result)
    result = re.sub(r'\bII~IIIA期\b', 'Ⅱ~ⅢA期', result)
    
    # 5. 转换章节标题中的"X期"（如"可手术 IIIA 或 IIIB"）
    # 处理章节标题中的IIIA、IIIB、IIIC（后面跟空格、或、括号等，包括全角括号）
    result = re.sub(r'\bIIIA\b(?=\s|或|\(|\)|（|）|期|、|，|。|$)', 'ⅢA', result)
    result = re.sub(r'\bIIIB\b(?=\s|或|\(|\)|（|）|期|、|，|。|$)', 'ⅢB', result)
    result = re.sub(r'\bIIIC\b(?=\s|或|\(|\)|（|）|期|、|，|。|$)', 'ⅢC', result)
    # 处理章节标题中的IA、IB、IIA、IIB、IV（后面跟、或期或空格）
    # 先处理"、IB期"这样的格式（更具体）
    result = re.sub(r'、IB期', '、ⅠB期', result)
    result = re.sub(r'、IIB期', '、ⅡB期', result)
    result = re.sub(r'、IA期', '、ⅠA期', result)
    result = re.sub(r'、IIA期', '、ⅡA期', result)
    # 再处理通用的
    result = re.sub(r'\bIA\b(?=、|期|\s)', 'ⅠA', result)
    result = re.sub(r'\bIB\b(?=、|期|\s)', 'ⅠB', result)
    result = re.sub(r'\bIIA\b(?=、|期|\s)', 'ⅡA', result)
    result = re.sub(r'\bIIB\b(?=、|期|\s)', 'ⅡB', result)
    result = re.sub(r'\bIV\b(?=期|\s)', 'Ⅳ', result)
    
    # 6. 转换表格中的"X期"（如"不可手术III期及IV期"）
    # 先处理组合形式（更具体）
    result = re.sub(r'III期及IV期', 'Ⅲ期及Ⅳ期', result)
    result = re.sub(r'III期及\s*IV期', 'Ⅲ期及Ⅳ期', result)
    # 再处理单个的
    result = re.sub(r'\bIII期\b(?!\w)', 'Ⅲ期', result)
    result = re.sub(r'\bIV期\b(?!\w)', 'Ⅳ期', result)
    result = re.sub(r'\bII期\b(?!\w)', 'Ⅱ期', result)
    result = re.sub(r'\bI期\b(?!\w)', 'Ⅰ期', result)
    
    # 7. 转换"X、Y、Z期"格式
    result = re.sub(r'\bIIIA、IIIB、IIIC期\b', 'ⅢA、ⅢB、ⅢC期', result)
    result = re.sub(r'\bⅢA、ⅢB、ⅢC期\b', 'ⅢA、ⅢB、ⅢC期', result)  # 如果已经是全角，保持不变
    
    # 8. 转换"X～Y期"格式（全角波浪号）
    result = re.sub(r'\bI～III期\b', 'Ⅰ～Ⅲ期', result)
    result = re.sub(r'\bII～III期\b', 'Ⅱ～Ⅲ期', result)
    result = re.sub(r'\bI～II期\b', 'Ⅰ～Ⅱ期', result)
    result = re.sub(r'\bIB～ⅢA期\b', 'ⅠB～ⅢA期', result)
    
    # 9. 转换表格中的"X、II期"格式
    result = re.sub(r'\bI、II期\b', 'Ⅰ、Ⅱ期', result)
    result = re.sub(r'\bII、III期\b', 'Ⅱ、Ⅲ期', result)
    
    # 10. 转换表格内容中的"IB*/II/III期"格式
    result = re.sub(r'IB\*/II/III期', 'IB*/Ⅱ/Ⅲ期', result)
    result = re.sub(r'II/III期', 'Ⅱ/Ⅲ期', result)
    result = re.sub(r'I/II期', 'Ⅰ/Ⅱ期', result)
    
    # 11. 转换"术后IB*/II/III期"格式
    result = re.sub(r'术后IB\*/II/III期', '术后IB*/Ⅱ/Ⅲ期', result)
    
    # 12. 统一章节标题中的空格（移除多余空格）
    # 处理"可手术 IIIA 或 IIIB"这样的格式，统一为"可手术ⅢA或ⅢB"
    result = re.sub(r'可手术\s+ⅢA\s+或\s+ⅢB', '可手术ⅢA或ⅢB', result)
    result = re.sub(r'可手术\s+IIIA\s+或\s+IIIB', '可手术ⅢA或ⅢB', result)
    # 处理括号前后的空格
    result = re.sub(r'（\s+', '（', result)  # 全角括号前
    result = re.sub(r'\s+）', '）', result)  # 全角括号后
    result = re.sub(r'\(\s+', '(', result)   # 半角括号前
    result = re.sub(r'\s+\)', ')', result)  # 半角括号后
    # 处理括号后的空格（如"(T3N2M0) 期"）
    result = re.sub(r'\)\s+期', ')期', result)  # 半角括号后
    result = re.sub(r'）\s+期', '）期', result)  # 全角括号后
    # 处理"、IIB 期"这样的格式，统一为"、ⅡB期"（移除空格）
    result = re.sub(r'、ⅡB\s+期', '、ⅡB期', result)
    result = re.sub(r'、ⅠB\s+期', '、ⅠB期', result)
    result = re.sub(r'、ⅡA\s+期', '、ⅡA期', result)
    result = re.sub(r'、ⅠA\s+期', '、ⅠA期', result)
    
    return result


def convert_roman_generic(content: str) -> str:
    """
    处理通用的罗马数字转换（补充遗漏的情况）
    但需要排除不应转换的情况
    """
    result = content
    
    # 定义转换映射（按长度从长到短排序，避免部分匹配）
    roman_map = [
        ('VIII', 'Ⅷ'),
        ('VII', 'Ⅶ'),
        ('III', 'Ⅲ'),
        ('II', 'Ⅱ'),
        ('VI', 'Ⅵ'),
        ('IV', 'Ⅳ'),
        ('IX', 'Ⅸ'),
    ]
    
    # 按长度从长到短处理
    for halfwidth, fullwidth in roman_map:
        # 匹配模式：罗马数字后跟"级推荐"、"期"、字母A/B/C、或标点符号
        pattern = r'\b' + re.escape(halfwidth) + r'(?=[级期ABC~～、，。\s]|$)'
        
        def replace_func(match):
            pos = match.start()
            # 检查是否在不应转换的上下文中
            if is_in_skip_context(result, pos, halfwidth):
                return match.group(0)  # 不转换
            return fullwidth
        
        result = re.sub(pattern, replace_func, result)
    
    # 处理单个字符I、V、X（需要更严格的上下文检查）
    # I: 仅在特定上下文中转换
    pattern_i = r'\bI(?=级推荐|期[ABC]|期\s|期[、，。~～]|$)'
    def replace_i(match):
        pos = match.start()
        if is_in_skip_context(result, pos, 'I'):
            return match.group(0)
        return 'Ⅰ'
    result = re.sub(pattern_i, replace_i, result)
    
    # V: 仅在特定上下文中转换（避免误转换BRAF V600等）
    pattern_v = r'\bV(?=级推荐|期[ABC]|期\s|期[、，。~～]|$)'
    def replace_v(match):
        pos = match.start()
        if is_in_skip_context(result, pos, 'V'):
            return match.group(0)
        return 'Ⅴ'
    result = re.sub(pattern_v, replace_v, result)
    
    # X: 仅在特定上下文中转换
    pattern_x = r'\bX(?=级推荐|期[ABC]|期\s|期[、，。~～]|$)'
    def replace_x(match):
        pos = match.start()
        if is_in_skip_context(result, pos, 'X'):
            return match.group(0)
        return 'Ⅹ'
    result = re.sub(pattern_x, replace_x, result)
    
    return result


def normalize_roman_characters(content: str) -> str:
    """
    统一罗马字符为全角格式（主函数）
    """
    result = content
    
    # 第一步：处理特定上下文（最精确，优先执行）
    result = convert_roman_in_specific_contexts(result)
    
    # 第二步：处理通用的罗马数字（补充遗漏的情况）
    result = convert_roman_generic(result)
    
    return result


def main():
    input_file = 'pro_data/2025_csco_nsclc_full_人工_clean.md'
    output_file = 'pro_data/2025_csco_nsclc_full_人工_clean.md'
    
    print(f"正在读取文件: {input_file}")
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 统计转换前的数量
    before_count = {
        'I级推荐': len(re.findall(r'\bI级推荐\b', content)),
        'II级推荐': len(re.findall(r'\bII级推荐\b', content)),
        'III级推荐': len(re.findall(r'\bIII级推荐\b', content)),
        'IA期': len(re.findall(r'\bIA期\b', content)),
        'IB期': len(re.findall(r'\bIB期\b', content)),
        'IIA期': len(re.findall(r'\bIIA期\b', content)),
        'IIB期': len(re.findall(r'\bIIB期\b', content)),
        'IIIA期': len(re.findall(r'\bIIIA期\b', content)),
        'IIIB期': len(re.findall(r'\bIIIB期\b', content)),
        'IIIC期': len(re.findall(r'\bIIIC期\b', content)),
        'IV期': len(re.findall(r'\bIV期\b', content)),
    }
    
    print("开始统一罗马字符为全角格式...")
    converted_content = normalize_roman_characters(content)
    
    # 统计转换后的数量
    after_count = {
        'Ⅰ级推荐': len(re.findall(r'Ⅰ级推荐', converted_content)),
        'Ⅱ级推荐': len(re.findall(r'Ⅱ级推荐', converted_content)),
        'Ⅲ级推荐': len(re.findall(r'Ⅲ级推荐', converted_content)),
        'ⅠA期': len(re.findall(r'ⅠA期', converted_content)),
        'ⅠB期': len(re.findall(r'ⅠB期', converted_content)),
        'ⅡA期': len(re.findall(r'ⅡA期', converted_content)),
        'ⅡB期': len(re.findall(r'ⅡB期', converted_content)),
        'ⅢA期': len(re.findall(r'ⅢA期', converted_content)),
        'ⅢB期': len(re.findall(r'ⅢB期', converted_content)),
        'ⅢC期': len(re.findall(r'ⅢC期', converted_content)),
        'Ⅳ期': len(re.findall(r'Ⅳ期', converted_content)),
    }
    
    print(f"\n转换统计:")
    print(f"  I级推荐: {before_count['I级推荐']} → Ⅰ级推荐: {after_count['Ⅰ级推荐']}")
    print(f"  II级推荐: {before_count['II级推荐']} → Ⅱ级推荐: {after_count['Ⅱ级推荐']}")
    print(f"  III级推荐: {before_count['III级推荐']} → Ⅲ级推荐: {after_count['Ⅲ级推荐']}")
    print(f"  IV期: {before_count['IV期']} → Ⅳ期: {after_count['Ⅳ期']}")
    print(f"  IIIA期: {before_count['IIIA期']} → ⅢA期: {after_count['ⅢA期']}")
    
    print(f"\n转换完成！")
    
    print(f"正在保存到: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(converted_content)
    
    print("保存完成！")


if __name__ == '__main__':
    main()

