import torch,sys,numpy as np,cv2
from transformers import pipeline
from PIL import Image
from spandrel import ModelLoader
p=pipeline('depth-estimation','depth-anything/Depth-Anything-V2-Small-hf'); m=ModelLoader().load_from_file('sr.pth').eval()
for k in sys.argv[1:]:
    im=Image.open(k+'.png').convert('RGB'); d=np.array(p(im)['predicted_depth'].squeeze(),dtype=np.float32); d=cv2.resize(d,(1024,576)); np.save(k+'_d.npy',(d-d.min())/(d.max()-d.min()))
    x=torch.from_numpy(np.array(im)).permute(2,0,1)[None].float()/255
    with torch.no_grad(): T=[m(x[:,:,max(0,y-16):y+208,:])[:,:,(16 if y else 0)*4:((16 if y else 0)+192)*4] for y in (0,192,384)]
    y=(torch.cat(T,2)[0].clamp(0,1)*255).byte().permute(1,2,0).numpy(); cv2.imwrite(k+'_x.png',cv2.resize(y,(2304,1296),interpolation=cv2.INTER_AREA)[:,:,::-1]); print(k)
