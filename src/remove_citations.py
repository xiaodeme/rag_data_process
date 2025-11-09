import os
import re

# 设置输入和输出目录
input_dir = r'e:\workspace\LLM_workspace\rag_data_process\pro_data'
output_dir = r'e:\workspace\LLM_workspace\rag_data_process\pro_data_no_citation'

# 创建输出目录（如果不存在）
os.makedirs(output_dir, exist_ok=True)

# 统计信息
file_count = 0
citation_count = 0

# 遍历输入目录中的所有文件
for filename in os.listdir(input_dir):
    if filename.endswith('.md'):
        file_count += 1
        input_path = os.path.join(input_dir, filename)
        output_path = os.path.join(output_dir, filename)
        
        with open(input_path, 'r', encoding='utf-8') as f:
            content = f.readlines()
        
        # 处理内容，删除引用文献
        processed_lines = []
        in_citation_section = False
        found_references_title = False
        
        for line in content:
            # 检查是否是"参考文献"标题
            if line.strip() in ['# 参考文献', '#参考文献']:
                citation_count += 1
                in_citation_section = True
                found_references_title = True
                continue
            
            # 检查是否是引用文献行（以[数字]开头）
            if re.match(r'^\[\d+\]', line.strip()):
                citation_count += 1
                in_citation_section = True
                continue
            
            # 如果已经找到参考文献标题或者正在处理引用文献部分
            if (found_references_title or in_citation_section):
                # 检查是否仍然是引用文献的内容
                # 引用文献通常包含作者、期刊名称、年份等信息
                # 我们可以通过一些特征来判断
                line_strip = line.strip()
                if line_strip:
                    # 常见的引用文献特征：包含期刊名称缩写、年份等
                    if any(keyword in line_strip.lower() for keyword in ['j ', 'j.', 'lancet', 'n engl j med', 'cancer', 'jama', 'ann oncol']):
                        citation_count += 1
                        continue
                    # 包含卷期页码格式的也可能是引用
                    if re.search(r'\d{4},\s*\d+(\s*\(\d+\))?\s*:\s*\d+', line_strip):
                        citation_count += 1
                        continue
                    # 以作者姓名格式开头的可能是引用的续行
                    if re.match(r'^[A-Z][A-Za-z]*(\s+[A-Z][A-Za-z]*)?(,\s*[A-Z][A-Za-z]*(\s+[A-Z][A-Za-z]*)?)*', line_strip):
                        citation_count += 1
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
                    citation_count += 1
                    continue
            elif in_citation_section and not line.strip():
                # 跳过引用部分的空行
                citation_count += 1
                continue
            else:
                # 正常内容，添加到处理后的行中
                processed_lines.append(line)
        
        # 保存处理后的内容
        with open(output_path, 'w', encoding='utf-8') as f:
            f.writelines(processed_lines)
        
        print(f"已处理文件: {filename}")

print(f"处理完成！")
print(f"共处理 {file_count} 个文件")
print(f"共删除 {citation_count} 行引用文献")
print(f"处理后的文件保存在: {output_dir}")