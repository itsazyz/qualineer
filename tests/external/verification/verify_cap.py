import numpy as np
from scipy import stats
x=np.array([10.02,9.98,10.01,10,9.97,10.03,10.01,9.99,10.02,10,9.98,10,10.02,10.01,9.99,10.01,10.04,10,9.98,10.02,10,9.99,10.01,10.03,9.98,10.02,10.01,9.99,10,10.01,9.97,10,10.02,10.01,9.99,10.05,10,9.96,10.02,10.01])
lsl,usl,T=9.9,10.1,10
n=len(x); m=x.mean(); mr=np.abs(np.diff(x)).mean(); sw=mr/1.128; so=x.std(ddof=1)
cp=(usl-lsl)/(6*sw); cpk=min(usl-m,m-lsl)/(3*sw); pp=(usl-lsl)/(6*so); ppk=min(usl-m,m-lsl)/(3*so)
cpm=(usl-lsl)/(6*np.sqrt(so**2+(m-T)**2))
ppmw=(stats.norm.sf((usl-m)/sw)+stats.norm.cdf((lsl-m)/sw))*1e6
ppmo=(stats.norm.sf((usl-m)/so)+stats.norm.cdf((lsl-m)/so))*1e6
site=dict(mean=10.00375,sigma_within=0.023868,sigma_overall=0.019307,cp=1.396571,cpk=1.3442,pp=1.726498,ppk=1.661755,cpm=1.694825,ppm_within=34.487569,ppm_overall=0.347949)
mine=dict(mean=m,sigma_within=sw,sigma_overall=so,cp=cp,cpk=cpk,pp=pp,ppk=ppk,cpm=cpm,ppm_within=ppmw,ppm_overall=ppmo)
for k in site: print(f"{k:14s} site={site[k]:<12} mine={mine[k]:.6f} match6dp={round(mine[k],6)==site[k]}")
# cpm with n-1 vs n
so_n=x.std(ddof=0); print('cpm(ddof0)',(usl-lsl)/(6*np.sqrt(so_n**2+(m-T)**2)), 'cpm using sum/(n-1) incl target', (usl-lsl)/(6*np.sqrt(((x-T)**2).sum()/(n-1))))
print('shapiro p', stats.shapiro(x).pvalue)
