#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数学公式转换分析脚本
分析pro_data_no_citation目录下所有文件中的数学公式，判断哪些可以通过规则转换，哪些需要大模型
"""

import os
import re
from typing import List, Dict, Tuple
from pathlib import Path


class FormulaAnalyzer:
    """数学公式分析器"""
    
    def __init__(self):
        # 数学公式匹配模式
        self.formula_patterns = [
            r'\$[^$]+\$',  # $...$ 格式
            r'\\\([^)]+\\\)',  # \(...\) 格式
            r'\\\[[^\]]+\\\]',  # \[...\] 格式
        ]
    
    def extract_formulas(self, content: str) -> List[Tuple[str, int, str]]:
        """提取所有数学公式"""
        formulas = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # 匹配所有公式模式
            for pattern in self.formula_patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    formula = match.group(0)
                    formulas.append((formula, line_num, line))
        
        return formulas
    
    def analyze_formula(self, formula: str, context: str) -> Dict:
        """分析单个公式是否可以规则转换"""
        analysis = {
            'formula': formula,
            'context': context,
            'can_use_rule': False,
            'rule': '',
            'before': formula,
            'after': formula,
            'reason': ''
        }
        
        original_formula = formula
        
        # 1. 检查格式统一问题（\mathbf vs \mathrm）
        if r'\mathbf{' in formula:
            # 检查是否应该统一为\mathrm
            if re.search(r'\\mathbf\{([TNM])\}_(\d+)', formula):
                analysis['can_use_rule'] = True
                analysis['rule'] = r'\mathbf -> \mathrm (格式统一)'
                analysis['after'] = re.sub(r'\\mathbf\{([TNM])\}', r'\\mathrm{\1}', formula)
                analysis['reason'] = '格式不一致，需要统一为\\mathrm格式'
                return analysis
        
        # 2. 检查parallel符号错误
        if r'\parallel' in formula and r'\mathbf{' in formula:
            if re.search(r'\\parallel\s*\\parallel\s*\\mathbf\{([AB])\}', formula):
                analysis['can_use_rule'] = True
                analysis['rule'] = r'\parallel \parallel \mathbf -> \mathrm{III}\mathrm'
                analysis['after'] = re.sub(r'\\parallel\s*\\parallel\s*\\mathbf\{([AB])\}', r'\\mathrm{III}\\mathrm{\1}', formula)
                analysis['reason'] = 'OCR识别错误：parallel符号被误识别，应该是III'
                return analysis
        
        # 3. 检查多余空格
        if re.search(r'\\mathrm\{[^}]+\}\s+\\mathrm', formula):
            analysis['can_use_rule'] = True
            analysis['rule'] = '去除多余空格'
            analysis['after'] = re.sub(r'\\mathrm\{([^}]+)\}\s+\\mathrm', r'\\mathrm{\1}\\mathrm', formula)
            analysis['reason'] = '公式中存在多余空格'
            return analysis
        
        # 4. 检查下标格式统一
        if re.search(r'\\mathrm\{([TNM])\}_\{(\d+)\}', formula):
            analysis['can_use_rule'] = True
            analysis['rule'] = '统一下标格式（去除大括号）'
            analysis['after'] = re.sub(r'\\mathrm\{([TNM])\}_\{(\d+)\}', r'\\mathrm{\1}_\2', formula)
            analysis['reason'] = '下标格式不统一，需要去除大括号'
            return analysis
        
        # 5. 检查是否需要大模型（复杂公式）
        if self._needs_llm(formula, context):
            analysis['can_use_rule'] = False
            analysis['rule'] = '需要大模型分析'
            analysis['reason'] = '公式结构复杂或需要语义理解，建议使用大模型'
            return analysis
        
        # 6. 格式正确，无需修改
        analysis['can_use_rule'] = True
        analysis['rule'] = '无需修改'
        analysis['reason'] = '公式格式正确，无需修改'
        return analysis
    
    def _needs_llm(self, formula: str, context: str) -> bool:
        """判断是否需要大模型"""
        # 复杂公式结构（需要语义理解或复杂转换）
        complex_patterns = [
            r'\\left\([^)]+\\right\)',  # 复杂括号（如矩阵、分段函数）
            r'\\frac\{[^}]+\}\{[^}]+\}',  # 分数（需要检查分子分母是否正确）
            r'\\sum|\\int|\\prod',  # 求和、积分、乘积（需要检查上下限）
            r'\\sqrt\{[^}]+\}',  # 根号（需要检查被开方数）
        ]
        
        for pattern in complex_patterns:
            if re.search(pattern, formula):
                return True
        
        # 包含多个嵌套结构（超过8层嵌套，可能需要语义理解）
        # 注意：TNM分期公式虽然嵌套较多，但格式固定，可以通过规则处理
        if formula.count('{') > 8 or formula.count('}') > 8:
            return True
        
        # 注意：\geqslant, \leqslant 等符号是标准LaTeX符号，不需要大模型
        # 简单的数学符号和表达式可以通过规则处理
        # TNM分期公式（如 \( {\mathrm{T}}_{3 - 4}{\mathrm{\;N}}_{1} \)）格式固定，可以通过规则处理
        
        return False
    
    def analyze_file(self, filepath: str) -> List[Dict]:
        """分析单个文件"""
        filename = os.path.basename(filepath)
        results = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            formulas = self.extract_formulas(content)
            
            for formula, line_num, line in formulas:
                # 获取上下文（前后各100个字符）
                formula_pos = line.find(formula)
                start = max(0, formula_pos - 100)
                end = min(len(line), formula_pos + len(formula) + 100)
                context = line[start:end]
                
                analysis = self.analyze_formula(formula, context)
                analysis['filename'] = filename
                analysis['line_number'] = line_num
                results.append(analysis)
        
        except Exception as e:
            print(f"处理文件失败 {filepath}: {e}")
        
        return results
    
    def analyze_directory(self, directory: str) -> List[Dict]:
        """分析目录下的所有文件"""
        all_results = []
        
        if not os.path.exists(directory):
            print(f"目录不存在: {directory}")
            return all_results
        
        md_files = []
        for root, dirs, files in os.walk(directory):
            for file in files:
                if file.endswith('.md'):
                    md_files.append(os.path.join(root, file))
        
        print(f"找到 {len(md_files)} 个Markdown文件")
        
        for filepath in sorted(md_files):
            print(f"分析文件: {os.path.basename(filepath)}")
            results = self.analyze_file(filepath)
            all_results.extend(results)
        
        return all_results
    
    def generate_report(self, results: List[Dict], output_file: str):
        """生成分析报告"""
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# 数学公式转换分析报告\n\n")
            f.write("本文档分析了pro_data_no_citation目录下所有文件中的数学公式，判断哪些可以通过规则转换，哪些需要大模型。\n\n")
            f.write("---\n\n")
            
            # 统计信息
            total = len(results)
            rule_fixable = sum(1 for r in results if r['can_use_rule'])
            llm_needed = total - rule_fixable
            
            f.write("## 统计信息\n\n")
            f.write(f"- 总公式数: {total}\n")
            f.write(f"- 可通过规则转换: {rule_fixable}\n")
            f.write(f"- 需要大模型: {llm_needed}\n\n")
            f.write("---\n\n")
            
            # 详细分析
            f.write("## 详细分析\n\n")
            
            for i, result in enumerate(results, 1):
                f.write(f"### 公式 {i}\n\n")
                f.write(f"- **文件名称**: `{result['filename']}`\n")
                f.write(f"- **行号**: {result['line_number']}\n")
                f.write(f"- **修改规则**: {result['rule'] if result['rule'] else '无'}\n")
                f.write(f"- **修改前内容**: `{result['before']}`\n")
                f.write(f"- **修改后内容**: `{result['after']}`\n")
                f.write(f"- **是否应该通过规则**: {'是' if result['can_use_rule'] else '否'}\n")
                f.write(f"- **原因**: {result['reason']}\n")
                f.write(f"- **上下文**: \n```\n{result['context']}\n```\n\n")
                f.write("---\n\n")


def main():
    """主函数"""
    input_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'pro_data_no_citation')
    output_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), '公式转换分析.md')
    
    analyzer = FormulaAnalyzer()
    print("开始分析数学公式...")
    
    results = analyzer.analyze_directory(input_dir)
    
    print(f"分析完成，共找到 {len(results)} 个公式")
    print(f"生成报告: {output_file}")
    
    analyzer.generate_report(results, output_file)
    
    print("分析报告已生成！")


if __name__ == "__main__":
    main()

