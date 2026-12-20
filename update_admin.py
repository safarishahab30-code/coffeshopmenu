path = r'C:\cafemenu\orders\admin.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the missing 'today' reference by ensuring today is defined as localdate
target_line = '"available_years": range(today.year - 5, today.year + 2),'
if target_line in content:
    content = content.replace(target_line, '"available_years": range(j_today.year - 5, j_today.year + 2),')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("SUCCESS: fixed 'today' to 'j_today' in admin.py!")
else:
    print("NOTICE: target line not found, checking alternative...")
