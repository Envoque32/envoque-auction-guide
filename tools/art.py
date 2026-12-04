import pymupdf, os, time
from PIL import Image
d=pymupdf.open('src/auction.pdf')
os.makedirs('repo/assets/img',exist_ok=True)
S=2.0
for i,p in enumerate(d):
    p.add_redact_annot(p.rect)
    p.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE, text=pymupdf.PDF_REDACT_TEXT_REMOVE)
    pix=p.get_pixmap(matrix=pymupdf.Matrix(S,S),colorspace=pymupdf.csRGB,alpha=False)
    im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    im.save(f'repo/assets/img/p{i+1:02d}.jpg',quality=84,optimize=True,progressive=True)
    print(i+1,im.size,flush=True)
