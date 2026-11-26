def dec(b):
    out=[];i=0
    while i<len(b):
        c=b[i]
        if (0x81<=c<=0x9f or 0xe0<=c<=0xef) and i+1<len(b) and 0x40<=b[i+1]<=0xfc:
            try: out.append(b[i:i+2].decode('cp932'));i+=2;continue
            except Exception: pass
        out.append('<%02X>'%c);i+=1
    return ''.join(out)
