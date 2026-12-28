
import torch,sys
from diffusers import AutoencoderKL
from PIL import Image
v=AutoencoderKL.from_pretrained('Tongyi-MAI/Z-Image-Turbo',subfolder='vae',torch_dtype=torch.float32)
for k in sys.argv[1:]:
    z=torch.load(k+'.lat').float()/v.config.scaling_factor+v.config.shift_factor
    with torch.no_grad(): x=v.decode(z).sample[0]
    Image.fromarray(((x/2+.5).clamp(0,1)*255).byte().permute(1,2,0).numpy()).save(k+'.png')
