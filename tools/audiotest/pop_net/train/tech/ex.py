import json,random
W='/home/user/work/app/nn/';N=open('/home/user/work/vs.txt').read().split() if __import__('os').path.exists('/home/user/work/vs.txt') else open('/home/user/work/v76.txt').read().split()
random.seed(4);random.shuffle(N);c=0
for n in N:
    A=json.load(open(W+f'n0/{n}.json'))['notes'];B=json.load(open(W+f't2/{n}.json'))['notes']
    L=[i for i,b in enumerate(B) if b[5]=='line']
    if L:
        t=B[L[0]][0];print(n);[print('  %.3f'%a[0],a[1],'mel' if a[3] else '',round(a[2]),'->',round(b[2]),b[5]) for a,b in zip(A,B) if t-.01<=a[0]<t+1.6];c+=1
    if c==4:break
