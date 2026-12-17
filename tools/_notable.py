import json,re,os
os.chdir(os.path.dirname(__file__))
w=json.load(open('_timeless_work.json',encoding='utf-8'))
notable=[o['src'] for o in w['dn'] if re.match(r'^Notable \d+\s*$',o['src'])]
nums=sorted([int(re.search(r'\d+',s).group()) for s in notable])
print('Notable N 数量:',len(notable),'编号',nums[0] if nums else '-','~',nums[-1] if nums else '-')
print('连续?',nums==list(range(nums[0],nums[-1]+1)) if nums else '-')
print('dn总数:',len(w['dn']))
print('非Notable数量:',len(w['dn'])-len(notable))
