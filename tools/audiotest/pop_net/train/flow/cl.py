import numpy as np
def clean(e,ok):
    """drop stretches where the notated positions do not match what was played (wrong beat or grid): local rms over 25 onsets, plus isolated misses"""
    a=np.minimum(np.abs(e),.09);c=np.convolve(np.pad(a**2,12,'edge'),np.ones(25)/25,'valid')**.5;b=c>.026
    b=np.convolve(b,np.ones(9),'same')>0;return ok&~b&(np.abs(e)<.07)
if __name__=='__main__':
    import pickle;R=[o for o in pickle.load(open('o.pkl','rb')) if o['split']=='train'];K=[clean(o['e'],o['ok']) for o in R];print('kept',np.mean(np.concatenate(K)),'before',np.mean(np.concatenate([o['ok'] for o in R])),'songs>60%',np.mean([k.mean()>.6 for k in K]))
    e=np.concatenate([o['e'][k] for o,k in zip(R,K)])*1e3;print('sd',e.std(),'true',np.sqrt(e.var()-85));z=[]
    for o,k in zip(R,K):h=np.where(k,o['e'],0);z.append([(h[j:]*h[:-j]).sum()/(h**2).sum() for j in(1,2,3,4,8,16)])
    print('ac',np.mean(z,0).round(3))
