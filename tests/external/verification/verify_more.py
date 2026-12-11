import numpy as np, itertools
from scipy import stats
ok=lambda a,b,t=5e-7: abs(a-b)<=t*max(1,abs(b))
res=[]
# ---- X̄-R
v=[10.02,9.98,10.01,10,9.97,10.03,10.01,9.99,10.02,10,9.98,10,10.02,10.01,9.99,10.01,10.04,10,9.98,10.02,10,9.99,10.01,10.03,9.98,10.02,10.01,9.99,10,10.01,9.97,10,10.02,10.01,9.99,10.08,10.06,10.09,10.07,10.05,10.01,9.99,10,10.02,9.98,10,10.01,9.99,10.02,10,10.01,9.98,10,10.03,9.99,10.02,10,9.99,10.01,10]
g=np.array(v).reshape(12,5); xb=g.mean(1); R=np.ptp(g,1); xbb=xb.mean(); Rb=R.mean()
d2,d3=2.326,0.864; A2=3/(d2*np.sqrt(5)); D4=1+3*d3/d2; D3=max(0,1-3*d3/d2)
mine=dict(cl=xbb,ucl=xbb+A2*Rb,lcl=xbb-A2*Rb,rcl=Rb,rucl=D4*Rb,sigma=Rb/d2)
site=dict(cl=10.0085,ucl=10.033014,lcl=9.983986,rcl=0.0425,rucl=0.08986,sigma=0.018272)
out=[(k,site[k],round(mine[k],6)) for k in site]
print('XbarR', out, 'table A2=0.577 ->', xbb+0.577*Rb, 'D4 2.114->',2.114*Rb, 'signals at', [i+1 for i in range(12) if xb[i]>mine['ucl'] or xb[i]<mine['lcl']])
# ---- p chart
d=[12,9,14,11,8,13,10,27,12,9,11,10,14,12,9,11,13,10,12,11]; n=[400,400,420,400,380,410,400,400,390,400,405,400,420,400,395,400,410,400,400,400]
pb=sum(d)/sum(n); u=[pb+3*np.sqrt(pb*(1-pb)/ni) for ni in n]; l=[max(0,pb-3*np.sqrt(pb*(1-pb)/ni)) for ni in n]
print('p', round(pb,6), 'site 0.029639', 'ucl400', round(u[0],6), 'site 0.055077', 'lcl400', round(l[0],6), 'site 0.004201','ucl420',round(u[2],6),'site 0.054464','signals',[i+1 for i in range(20) if d[i]/n[i]>u[i]])
# ---- pareto
c=[330,260,170,55,40,30,24,18,14,9]; tot=sum(c); cum=np.cumsum(c)/tot*100
print('pareto total',tot,'cum', [round(x,2) for x in cum])
# ---- acceptance
N,nn,cc=2000,125,3
pa=lambda p: stats.binom.cdf(cc,nn,p)
ps=np.linspace(0,0.2,20001); aoq=ps*np.array([pa(p) for p in ps])*(N-nn)/N
print('Pa(AQL1%)',round(pa(0.01)*100,6),'site 96.255094','Pa(LTPD5%)',round(pa(0.05)*100,6),'site 12.37847','AOQL',round(aoq.max()*100,6),'site 1.456903', 'hypergeom Pa(1%)', round(stats.hypergeom.cdf(cc,N,int(0.01*N),nn)*100,4))
# ---- CPM
acts={'A':(3,[]),'B':(5,['A']),'C':(4,['A']),'D':(6,['B','C']),'E':(2,['B']),'F':(2,['D','E']),'G':(3,['E']),'H':(1,['F','G'])}
ES,EF={},{}
for k in 'ABCDEFGH':
    ES[k]=max([EF[p] for p in acts[k][1]],default=0); EF[k]=ES[k]+acts[k][0]
T=max(EF.values()); LF,LS={},{}
for k in reversed('ABCDEFGH'):
    succ=[s for s in acts if k in acts[s][1]]; LF[k]=min([LS[s] for s in succ],default=T); LS[k]=LF[k]-acts[k][0]
print('CPM T',T,'critical',[k for k in 'ABCDEFGH' if LS[k]==ES[k]],'slack',{k:LS[k]-ES[k] for k in 'ABCDEFGH'})
# ---- TPM
M=[(450,47,1,19271,18848,3,35),(450,22,1.2,18900,18700,1,15),(450,80,30,640,610,4,60)]
A=[(p-dn)/p for p,dn,*_ in M]; P=[(ic*tc/60)/(p-dn) for p,dn,ic,tc,*_ in M]; Q=[gc/tc for *_,tc,gc,f,r in [(m[0],m[1],m[2],m[3],m[4],m[5],m[6]) for m in M]]
Q=[m[4]/m[3] for m in M]
oee_w=sum(m[2]*m[4]/60 for m in M)/sum(m[0] for m in M)
print('A mean',np.mean(A)*100,'P mean',np.mean(P)*100,'Q mean',np.mean(Q)*100,'OEE weighted',oee_w*100,'product of means',np.mean(A)*np.mean(P)*np.mean(Q)*100)
up=[m[0]-m[1] for m in M]; fails=[m[5] for m in M]; rep=[m[6] for m in M]
print('MTBF per machine',[u/f for u,f in zip(up,fails)],'mean',np.mean([u/f for u,f in zip(up,fails)]),'pooled',sum(up)/sum(fails))
print('MTTR per machine',[r/f for r,f in zip(rep,fails)],'mean',np.mean([r/f for r,f in zip(rep,fails)]),'pooled',sum(rep)/sum(fails))
# ---- DOE
rows=[(-1,-1,-1,60),(1,-1,-1,72),(-1,1,-1,54),(1,1,-1,68),(-1,-1,1,52),(1,-1,1,83),(-1,1,1,45),(1,1,1,80),(-1,-1,-1,62),(1,-1,-1,74),(-1,1,-1,52),(1,1,-1,66),(-1,-1,1,50),(1,-1,1,85),(-1,1,1,47),(1,1,1,78)]
X=np.array(rows,float); y=X[:,3]
terms={'A':X[:,0],'B':X[:,1],'C':X[:,2],'AB':X[:,0]*X[:,1],'AC':X[:,0]*X[:,2],'BC':X[:,1]*X[:,2],'ABC':X[:,0]*X[:,1]*X[:,2]}
eff={k:(y[t>0].mean()-y[t<0].mean()) for k,t in terms.items()}
# pure error from replicates
cells={}
for r in rows: cells.setdefault(r[:3],[]).append(r[3])
sse=sum(((np.array(v)-np.mean(v))**2).sum() for v in cells.values()); dfe=len(rows)-len(cells); mse=sse/dfe
pv={k:2*stats.t.sf(abs(e/2)/np.sqrt(mse/len(rows)),dfe) for k,e in eff.items()}
print('DOE effects',eff); print('DOE p',{k:round(v,6) for k,v in pv.items()})
