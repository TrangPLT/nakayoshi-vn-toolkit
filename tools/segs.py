"""Segment scanner: maximal runs of 2-byte chars + C2/C3 inside script banks."""
def valid_lead(b): return 0x81<=b<=0x9f or 0xe0<=b<=0xea
def scan(rom,lo,hi):
    segs=[];i=lo
    while i<hi-1:
        if valid_lead(rom[i]) and 0x40<=rom[i+1]<=0xfc and rom[i+1]!=0x7f:
            s=i;n=0
            while i<hi-1:
                b=rom[i]
                if valid_lead(b) and 0x40<=rom[i+1]<=0xfc and rom[i+1]!=0x7f: i+=2;n+=1
                elif b in (0xC2,0xC3) and n>0: i+=1
                else: break
            # trim trailing C2/C3? keep them
            segs.append((s,i,n))
        else: i+=1
    return segs
