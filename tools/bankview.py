import sys
from PIL import Image
d=open(sys.argv[1],'rb').read()
def tile(b):
    px=[]
    for y in range(8):
        lo,hi=b[y*2],b[y*2+1]
        px.append([((lo>>(7-x))&1)|(((hi>>(7-x))&1)<<1) for x in range(8)])
    return px
pal=[255,170,85,0]
def bank(n,out):
    im=Image.new('L',(128,128),255)
    for t in range(256):
        o=n*0x4000+t*16
        px=tile(d[o:o+16])
        for y in range(8):
            for x in range(8):
                im.putpixel(((t%16)*8+x,(t//16)*8+y),pal[px[y][x]])
    return im
if __name__=='__main__':
    first=int(sys.argv[2]);cnt=int(sys.argv[3]);out=sys.argv[4]
    cols=8
    rows=(cnt+cols-1)//cols
    sheet=Image.new('L',(cols*132,rows*132),128)
    for i in range(cnt):
        sheet.paste(bank(first+i,None),((i%cols)*132,(i//cols)*132))
    sheet.save(out)
