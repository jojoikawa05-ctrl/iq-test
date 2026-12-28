import torch,time,gc,os,sys
from diffusers import ZImagePipeline
torch.set_num_threads(4); R='Tongyi-MAI/Z-Image-Turbo'; t0=time.time(); L=lambda *a:print(round(time.time()-t0),*a,flush=True)
ST=", premium 2D animated film still, cel shading, clean dark outlines on characters, richly detailed painted 3D background, cinematic volumetric lighting, warm rim light, depth of field, vivid colours"
HERO="cartoon boy with messy chestnut-brown hair, huge round white eyes with small black pupils, freckles, "
P=dict(
 giant="Epic low angle from street level: a colossal skyscraper-sized "+HERO+"wearing a yellow sleeveless basketball jersey, towering above a city at golden sunset, head and shoulders higher than the tallest buildings, scared embarrassed face looking down, one hand on a rooftop, tiny cars and tiny people running on the street below, a small helicopter near his head, atmospheric haze, enormous scale"+ST,
 face="Extreme close-up portrait, "+HERO+"yellow hoodie, nervous fake smile, one sweat drop on forehead, eyes looking sideways, face centred, blurred school cafeteria in background, warm window light"+ST,
 arena="Inside a huge basketball arena at night, seen from behind and below: "+HERO+"wearing a yellow basketball jersey, standing alone at centre court holding a microphone, facing the camera, thousands of spectators in dark stands, bright spotlights beams, confetti, big moment"+ST)
if not os.path.exists('emb2.pt'):
    p=ZImagePipeline.from_pretrained(R,transformer=None,vae=None,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True); L('te loaded')
    with torch.no_grad(): E={k:p.encode_prompt(v,do_classifier_free_guidance=False,device='cpu')[0] for k,v in P.items()}
    torch.save(E,'emb2.pt'); del p; gc.collect(); L('encoded')
E=torch.load('emb2.pt')
p=ZImagePipeline.from_pretrained(R,text_encoder=None,tokenizer=None,vae=None,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True); L('dit loaded')
for k in sys.argv[1:]:
    z=p(prompt=None,prompt_embeds=E[k],height=576,width=1024,num_inference_steps=8,guidance_scale=0.,output_type='latent',generator=torch.Generator().manual_seed(7)).images; torch.save(z,k+'.lat'); L('saved',k)
