import torch,time,gc,os,sys
from diffusers import ZImagePipeline
torch.set_num_threads(4); R='Tongyi-MAI/Z-Image-Turbo'; t0=time.time(); L=lambda *a:print(round(time.time()-t0),*a,flush=True)
ST=", premium 2D animated film still, cel shading, clean dark outlines on characters, richly detailed painted 3D background, cinematic volumetric lighting, warm rim light, depth of field, vivid colours"
HERO="cartoon boy with messy chestnut-brown hair, huge round white eyes with small black pupils, freckles, "
P=dict(giant="Flat 2D cel-shaded cartoon, hand-drawn TV animation style with thin black outlines. A giant "+HERO+"wearing a yellow basketball jersey, stands waist-deep among small city buildings that only reach his chest, he is as tall as a mountain, scared embarrassed face looking at the viewer, mouth open, hands raised, tiny cars on the street far below, a tiny helicopter beside his head, orange sunset sky with clouds"+ST)
if not os.path.exists('emb3.pt'):
    p=ZImagePipeline.from_pretrained(R,transformer=None,vae=None,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True); L('te loaded')
    with torch.no_grad(): E={k:p.encode_prompt(v,do_classifier_free_guidance=False,device='cpu')[0] for k,v in P.items()}
    torch.save(E,'emb3.pt'); del p; gc.collect(); L('encoded')
E=torch.load('emb3.pt')
p=ZImagePipeline.from_pretrained(R,text_encoder=None,tokenizer=None,vae=None,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True); L('dit loaded')
for k in sys.argv[1:]:
    z=p(prompt=None,prompt_embeds=E[k],height=576,width=1024,num_inference_steps=8,guidance_scale=0.,output_type='latent',generator=torch.Generator().manual_seed(11)).images; torch.save(z,k+'.lat'); L('saved',k)
