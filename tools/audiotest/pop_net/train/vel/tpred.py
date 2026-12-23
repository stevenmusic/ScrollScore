import sys;sys.path.insert(0,'.')
from eval_gen import *
t=sys.argv[1];torch.set_num_threads(1);TR=pickle.load(open('train.pkl','rb'));Z=[a.astype(np.float32) for a,_ in predict(load(t),TR)];pickle.dump(Z,open(f'tp_{t}.pkl','wb'));print('done',t)
