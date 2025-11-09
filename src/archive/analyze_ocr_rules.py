#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR识别错误修复规则提取脚本
分析pro_data_no_citation目录下的所有markdown文件，提取系统性的OCR错误修复规则
"""

import os
import re
import json
from typing import List, Dict, Tuple, Optional
from pathlib import Path


class OCRRuleExtractor:
    """OCR错误规则提取器"""
    
    def __init__(self, rules_file: str = "OCR识别错误修复规则.md"):
        self.rules_file = rules_file
        self.processed_files_file = ".processed_files.json"
        self.processed_files = self._load_processed_files()
        
        # 定义OCR错误检测规则
        # 格式: (错误模式, 修复后内容, 规则描述, 修复原因)
        self.error_patterns = [
            # 1. rowspan引号错误: rowspan="2" -> rowspan=2
            (
                r'rowspan="(\d+)"',
                r'rowspan=\1',
                r'rowspan="(\d+)" -> rowspan=\1',
                "HTML表格属性rowspan的值不应该使用引号，这是OCR识别时误加的引号"
            ),
            # 2. 标题中多余的竖线: |A、|B期 -> IA、IB期 或 IIA、IIB期
            (
                r'#\s*(\d+\.\d+)\s*\|A、\|B期',
                r'# \1 IA、IB期',
                r'#\s*(\d+\.\d+)\s*\|A、\|B期 -> # \1 IA、IB期',
                "标题中多余的竖线是OCR识别错误，应该根据上下文判断是IA、IB期还是IIA、IIB期"
            ),
            # 3. 表格内容中多余的竖线: |A、|B期 -> IA、IB期
            (
                r'\|A、\|B期',
                r'IA、IB期',
                r'\|A、\|B期 -> IA、IB期',
                "表格内容中多余的竖线是OCR识别错误，应该根据上下文判断是IA、IB期还是IIA、IIB期"
            ),
            # 4. 字符识别错误: 产术 -> 可手术（带上下文约束，更精确）
            # 匹配"产术"后跟分期信息的情况，如"产术ⅢA"、"产术ⅢB"、"产术期"等
            # 注意：这个规则会多次应用，直到所有匹配都被替换
            (
                r'产术(ⅢA|ⅢB|III[AB]|期)',
                r'可手术\1',
                r'产术(ⅢA|ⅢB|III[AB]|期) -> 可手术\1',
                "OCR将'可手术'误识别为'产术'，这是字符识别错误。只在'产术'后跟分期信息时替换，避免误修复。规则会多次应用以处理连续出现的情况"
            ),
            # 4.1 标题中的产术（更精确的匹配，优先匹配标题）
            (
                r'#\s*产术(ⅢA|ⅢB|III[AB]|期)',
                r'# 可手术\1',
                r'#\s*产术(ⅢA|ⅢB|III[AB]|期) -> # 可手术\1',
                "标题中OCR将'可手术'误识别为'产术'，这是字符识别错误。规则会多次应用以处理'产术ⅢA或ⅢB'这种情况"
            ),
            # 4.2 处理"或产术"的情况（如"产术ⅢA或产术ⅢB"）
            (
                r'或产术(ⅢA|ⅢB|III[AB]|期)',
                r'或可手术\1',
                r'或产术(ⅢA|ⅢB|III[AB]|期) -> 或可手术\1',
                "处理'或产术'的情况，如'产术ⅢA或产术ⅢB'中的第二个'产术'"
            ),
            # 5. 标题缺少I: # A、IB期 -> # IA、IB期
            (
                r'#\s+A、IB期',
                r'# IA、IB期',
                r'#\s+A、IB期 -> # IA、IB期',
                "标题中缺少罗马数字I，这是OCR识别遗漏"
            ),
            # 6. 数学公式中的错误: $\parallel \parallel \mathbf{A}$ -> $\mathrm{III}\mathrm{A}$
            (
                r'\$\s*\\parallel\s*\\parallel\s*\\mathbf\{A\}\s*\$',
                r'$\\mathrm{III}\\mathrm{A}$',
                r'$\parallel \parallel \mathbf{A}$ -> $\mathrm{III}\mathrm{A}$',
                "数学公式中的parallel符号被误识别，应该是罗马数字III"
            ),
            # 7. 数学公式中的错误: $\parallel \parallel \mathbf{B}$ -> $\mathrm{III}\mathrm{B}$
            (
                r'\$\s*\\parallel\s*\\parallel\s*\\mathbf\{B\}\s*\$',
                r'$\\mathrm{III}\\mathrm{B}$',
                r'$\parallel \parallel \mathbf{B}$ -> $\mathrm{III}\mathrm{B}$',
                "数学公式中的parallel符号被误识别，应该是罗马数字III"
            ),
        ]
    
    def _load_processed_files(self) -> set:
        """加载已处理文件列表"""
        if os.path.exists(self.processed_files_file):
            try:
                with open(self.processed_files_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return set(data.get('processed_files', []))
            except:
                return set()
        return set()
    
    def _save_processed_files(self):
        """保存已处理文件列表"""
        try:
            with open(self.processed_files_file, 'w', encoding='utf-8') as f:
                json.dump({'processed_files': list(self.processed_files)}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存已处理文件列表失败: {e}")
    
    def _find_errors_in_content(self, content: str, filename: str) -> List[Dict]:
        """在内容中查找OCR错误"""
        errors = []
        
        for pattern, replacement, rule_desc, reason in self.error_patterns:
            matches = list(re.finditer(pattern, content))
            if matches:
                for match in matches:
                    # 获取匹配的上下文（前后各50个字符）
                    start = max(0, match.start() - 50)
                    end = min(len(content), match.end() + 50)
                    context = content[start:end]
                    
                    # 获取修改前后的内容
                    before = match.group(0)
                    after = re.sub(pattern, replacement, before)
                    
                    # 如果修改后内容与修改前相同，跳过
                    if before == after:
                        continue
                    
                    errors.append({
                        'filename': filename,
                        'before': before,
                        'after': after,
                        'rule': rule_desc,
                        'reason': reason,
                        'line_number': content[:match.start()].count('\n') + 1,
                        'context': context
                    })
        
        return errors
    
    def _append_rule_to_file(self, error: Dict):
        """将规则追加到规则文件"""
        # 如果文件不存在，创建文件并写入标题
        if not os.path.exists(self.rules_file):
            with open(self.rules_file, 'w', encoding='utf-8') as f:
                f.write("# OCR识别错误修复规则\n\n")
                f.write("本文档记录了在处理OCR识别的Markdown文件过程中发现的系统性错误及其修复规则。\n\n")
                f.write("---\n\n")
        
        # 追加规则
        with open(self.rules_file, 'a', encoding='utf-8') as f:
            f.write(f"## 规则记录\n\n")
            f.write(f"- **文件名称**: `{error['filename']}`\n")
            f.write(f"- **行号**: {error['line_number']}\n")
            f.write(f"- **修改前内容**: `{error['before']}`\n")
            f.write(f"- **修改后内容**: `{error['after']}`\n")
            f.write(f"- **修改规则**: `{error['rule']}`\n")
            f.write(f"- **修改原因**: {error['reason']}\n")
            f.write(f"- **上下文**: \n```\n{error['context']}\n```\n\n")
            f.write("---\n\n")
    
    def analyze_file(self, filepath: str) -> int:
        """分析单个文件，返回发现的错误数量"""
        filename = os.path.basename(filepath)
        
        # 检查是否已处理
        if filename in self.processed_files:
            print(f"  跳过已处理文件: {filename}")
            return 0
        
        print(f"  分析文件: {filename}")
        
        try:
            # 读取文件内容
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找错误
            errors = self._find_errors_in_content(content, filename)
            
            # 将每个错误写入规则文件
            for error in errors:
                self._append_rule_to_file(error)
            
            # 标记文件为已处理
            self.processed_files.add(filename)
            self._save_processed_files()
            
            print(f"    发现 {len(errors)} 处错误")
            return len(errors)
            
        except Exception as e:
            print(f"    处理文件失败: {e}")
            return 0
    
    def analyze_directory(self, directory: str):
        """分析目录下的所有markdown文件"""
        if not os.path.exists(directory):
            print(f"目录不存在: {directory}")
            return
        
        print(f"开始分析目录: {directory}")
        
        # 获取所有markdown文件
        md_files = []
        for root, dirs, files in os.walk(directory):
            for file in files:
                if file.endswith('.md'):
                    md_files.append(os.path.join(root, file))
        
        print(f"找到 {len(md_files)} 个Markdown文件")
        
        total_errors = 0
        for filepath in sorted(md_files):
            errors_count = self.analyze_file(filepath)
            total_errors += errors_count
        
        print(f"\n分析完成！")
        print(f"总共发现 {total_errors} 处错误")
        print(f"修复规则已保存到: {self.rules_file}")


def main():
    """主函数"""
    # 配置参数
    input_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'pro_data_no_citation')
    rules_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'OCR识别错误修复规则.md')
    
    # 创建提取器并分析
    extractor = OCRRuleExtractor(rules_file)
    extractor.analyze_directory(input_dir)


if __name__ == "__main__":
    main()

