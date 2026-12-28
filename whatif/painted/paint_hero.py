import torch,time,gc,os,sys
from diffusers import ZImagePipeline
torch.set_num_threads(4); R='Tongyi-MAI/Z-Image-Turbo'; t0=time.time(); L=lambda *a:print(round(time.time()-t0),*a,flush=True)
ST=", premium 2D animated film still, cel shading, clean dark outlines on characters, richly detailed painted 3D background, cinematic volumetric lighting, warm rim light, depth of field, vivid colours"
P=dict(
 bg="Empty high school hallway, blue lockers along both walls, glossy tiled floor with reflections, big window at the end with golden morning sunbeams, posters, no people"+ST,
 hero="Original cartoon hero: teenage boy with a big round cream-coloured head, messy chestnut-brown hair, huge expressive white oval eyes, small freckles, bright yellow hoodie with white strings, blue jeans, red sneakers, standing in a high school hallway with blue lockers, shocked open mouth, looking down at his own legs that have grown too long, hoodie too short, golden window light, students staring behind him"+ST,
 giant="Low angle street view: a colossal 250 foot tall cartoon teenage boy with a big round cream-coloured head, messy chestnut-brown hair, huge expressive white oval eyes, yellow basketball jersey, crouching among city skyscrapers at sunset, worried embarrassed face, tiny cars and tiny people pointing up on the street, helicopter with searchlight near his ear, epic scale, haze"+ST)
if not os.path.exists('emb.pt'):
    p=ZImagePipeline.from_pretrained(R,transformer=None,vae=None,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True); L('te loaded')
    with torch.no_grad(): E={k:p.encode_prompt(v,do_classifier_free_guidance=False,device='cpu')[0] for k,v in P.items()}
    torch.save(E,'emb.pt'); del p; gc.collect(); L('encoded')
E=torch.load('emb.pt')
p=ZImagePipeline.from_pretrained(R,text_encoder=None,tokenizer=None,vae=None,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True); L('dit loaded')
for k in sys.argv[1:]:
    z=p(prompt=None,prompt_embeds=E[k],height=576,width=1024,num_inference_steps=8,guidance_scale=0.,output_type='latent',generator=torch.Generator().manual_seed(7)).images; torch.save(z,k+'.lat'); L('saved',k)
