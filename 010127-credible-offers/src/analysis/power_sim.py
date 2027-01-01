import math,random,json
from pathlib import Path
def inv_norm(p):
    a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00]
    b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01]
    c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00]
    d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00]
    pl=0.02425
    if p<pl:
        q=math.sqrt(-2*math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p>1-pl:
        q=math.sqrt(-2*math.log(1-p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q=p-0.5; r=q*q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
def powered(n,p1,p2,rho,k1,k2,reps=1000,seed=20261228):
    rng=random.Random(seed); th1=inv_norm(1-p1); th2=inv_norm(1-p2); sq=math.sqrt(rho); se=math.sqrt(1-rho); hits=0
    for _ in range(reps):
        ds=[]
        for i in range(n):
            u=rng.gauss(0,1)
            a1=[int(sq*u+se*rng.gauss(0,1)>th1) for _ in range(k1)]
            a2=[int(sq*u+se*rng.gauss(0,1)>th2) for _ in range(k2)]
            ds.append(sum(a1)/k1-sum(a2)/k2)
        m=sum(ds)/n; var=sum((d-m)**2 for d in ds)/(n-1)
        if var>0 and abs(m)/math.sqrt(var/n)>1.959963984540054: hits+=1
    return hits/reps
def mde(p1,p2,rho,k1,k2,lo=0.001,hi=0.20):
    for _ in range(12):
        mid=(lo+hi)/2
        if powered(100,p1,p2+mid,rho,k1,k2)>=0.8: hi=mid
        else: lo=mid
    return round(hi*100,1)
out={'note':'Simulation only; 100 cheat cases; two-sided alpha 0.05; 80% power; correlated latent model; independent arm errors; paired by case. Equal-length main 1 = avg 9 CP arms - avg 9 OS arms, no length subtraction.','base_0.55':{},'base_0.65':{}}
for base,key in [(0.55,'base_0.55'),(0.65,'base_0.65')]:
    for rho in (0.3,0.5,0.7):
        out[key][str(rho)]={'main1_equal_length_9v9':mde(base,base,rho,9,9),'main1_single_pair':mde(base,base,rho,1,1),'main2_2v2':mde(base,base,rho,2,2),'main3_7v1':mde(base,base,rho,7,1)}
print(json.dumps(out,indent=1))
open(str(Path(__file__).with_name('EQUAL_LENGTH_SIM.json')),'w').write(json.dumps(out,indent=1)+'\n')
