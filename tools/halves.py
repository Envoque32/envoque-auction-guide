"""Half-page crops of every real spread for phone cards (pNN_L / pNN_R)."""
from PIL import Image
import glob, os
for f in sorted(glob.glob('repo/assets/img/p[0-9][0-9].jpg')):
    n=os.path.basename(f)[:3]
    im=Image.open(f); w,h=im.size
    if abs(w/h-1.414)<0.05:  # landscape spread
        im.crop((0,0,w//2,h)).save(f'repo/assets/img/{n}_L.jpg',quality=84,optimize=True,progressive=True)
        im.crop((w//2,0,w,h)).save(f'repo/assets/img/{n}_R.jpg',quality=84,optimize=True,progressive=True)
        print(n,'split',w,h,flush=True)
    else: print(n,'single',w,h,flush=True)
