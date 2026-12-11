import math, numpy as np
from scipy import stats
rows=[
# dataset, statistic, certified, site
("Norris (انحدار)","B0 (الثابت)",-0.262323073774029,-0.262323),
("Norris (انحدار)","B1 (الميل)",1.00211681802045,1.002117),
("Norris (انحدار)","الانحراف المعياري للبواقي",0.884796396144373,0.884796),
("Norris (انحدار)","R²",0.999993745883712,0.999994),
("SiRstv (ANOVA)","F",1.18046237440255,1.180462),
("SiRstv (ANOVA)","SS بين",5.11462616e-02,0.051146),
("SiRstv (ANOVA)","SS داخل",2.1663656e-01,0.216637),
("SiRstv (ANOVA)","MS داخل",1.0831828e-02,0.010832),
("SiRstv (ANOVA)","R²",1.90999039051129e-01,0.190999),
("AtmWtAg (ANOVA)","F",1.5946733567793e+01,15.946734),
("AtmWtAg (ANOVA)","R²",2.57426544538321e-01,0.257427),
("Michelso (وصفي)","المتوسط",299.8524,299.8524),
("Michelso (وصفي)","الانحراف المعياري",0.0790105478190518,0.079011),
("NumAcc4 (وصفي، صعب)","المتوسط",10000000.2,10000000.2),
("NumAcc4 (وصفي، صعب)","الانحراف المعياري",0.1,0.1),
]
def lre(x,c):
    if x==c: return float('inf')
    return -math.log10(abs(x-c)/abs(c))
def dp6(c): return round(c,6)
allok=True
for d,s,c,x in rows:
    ok = (round(c,6)==x) or (abs(x-c)<=5e-7*1.0000001)
    allok &= ok
    L=lre(x,c)
    print(f"{d} | {s} | {c:.12g} | {x} | {'∞' if L==float('inf') else f'{L:.1f}'} | {'مطابق' if ok else 'غير مطابق'}")
print('ALL OK', allok)
