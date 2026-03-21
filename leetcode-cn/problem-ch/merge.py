import os

# 1. 设置路径（请修改为你的实际文件夹路径）
folder_path = r'D:\ruanchuang\leetcode-problemset\leetcode-cn\problem-ch' 
output_filename = 'all_problems.html'

# 2. 获取并排序所有 HTML 文件
html_files = [f for f in os.listdir(folder_path) if f.endswith('.html')]
html_files.sort()  # 按文件名排序

with open(output_filename, 'w', encoding='utf-8') as outfile:
    # 写入 HTML 头部，确保中文不乱码
    outfile.write('<!DOCTYPE html><html><head><meta charset="utf-8"><title>合并文档</title></head><body>\n')
    outfile.write('<h1 style="text-align:center;">力扣/题目汇总文档</h1>\n')
    outfile.write('<hr>\n')

    for filename in html_files:
        file_path = os.path.join(folder_path, filename)
        with open(file_path, 'r', encoding='utf-8') as infile:
            content = infile.read()
            # 在合并处添加一个文件名标题和分割线
            outfile.write(f'<section style="margin-bottom: 50px;">')
            outfile.write(f'<h2 style="color: #2c3e50; border-bottom: 2px solid #eee;">源文件：{filename}</h2>\n')
            outfile.write(content)
            outfile.write('\n</section><hr>\n')
            
    outfile.write('</body></html>')

print(f"成功！已合并 {len(html_files)} 个文件到: {output_filename}")