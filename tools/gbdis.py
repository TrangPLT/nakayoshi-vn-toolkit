"""Minimal Game Boy (SM83) disassembler."""
import sys
R=['b','c','d','e','h','l','(hl)','a']
RP=['bc','de','hl','sp']
RP2=['bc','de','hl','af']
CC=['nz','z','nc','c']
ALU=['add a,','adc a,','sub ','sbc a,','and ','xor ','or ','cp ']
def dis(rom,off,addr=None,mem=None):
    """returns (text,len)"""
    g=lambda i: rom[off+i] if off+i<len(rom) else 0
    o=g(0)
    if o==0x00: return 'nop',1
    if o==0x10: return 'stop',2
    if o==0x08: return 'ld (%04X),sp'%(g(1)|g(2)<<8),3
    if o==0x76: return 'halt',1
    if o in (0xCB,):
        c=g(1);r=R[c&7];x=c>>6;y=(c>>3)&7
        if x==0: return ['rlc','rrc','rl','rr','sla','sra','swap','srl'][y]+' '+r,2
        return ['','bit','res','set'][x]+' %d,%s'%(y,r),2
    x=o>>6;y=(o>>3)&7;z=o&7
    if x==0:
        if z==0:
            if y==3: 
                d=g(1);d=d-256 if d>127 else d
                t=(addr if addr is not None else off)+2+d
                return 'jr %04X'%t,2
            if y>=4:
                d=g(1);d=d-256 if d>127 else d
                t=(addr if addr is not None else off)+2+d
                return 'jr %s,%04X'%(CC[y-4],t),2
        if z==1:
            if y&1==0: return 'ld %s,%04X'%(RP[y>>1],g(1)|g(2)<<8),3
            return 'add hl,%s'%RP[y>>1],1
        if z==2:
            m=['(bc)','(de)','(hl+)','(hl-)'][y>>1]
            return ('ld %s,a'%m if y&1==0 else 'ld a,%s'%m),1
        if z==3: return ('inc ' if y&1==0 else 'dec ')+RP[y>>1],1
        if z==4: return 'inc '+R[y],1
        if z==5: return 'dec '+R[y],1
        if z==6: return 'ld %s,%02X'%(R[y],g(1)),2
        if z==7: return ['rlca','rrca','rla','rra','daa','cpl','scf','ccf'][y],1
    if x==1: return 'ld %s,%s'%(R[y],R[z]),1
    if x==2: return ALU[y]+R[z],1
    if z==0:
        if y<4: return 'ret '+CC[y],1
        if y==4: return 'ldh (FF%02X),a'%g(1),2
        if y==5: return 'add sp,%d'%(g(1)-256 if g(1)>127 else g(1)),2
        if y==6: return 'ldh a,(FF%02X)'%g(1),2
        if y==7: return 'ld hl,sp+%d'%(g(1)),2
    if z==1:
        if y&1==0: return 'pop '+RP2[y>>1],1
        return ['ret','reti','jp hl','ld sp,hl'][y>>1],1
    if z==2:
        if y<4: return 'jp %s,%04X'%(CC[y],g(1)|g(2)<<8),3
        if y==4: return 'ld (ff00+c),a',1
        if y==5: return 'ld (%04X),a'%(g(1)|g(2)<<8),3
        if y==6: return 'ld a,(ff00+c)',1
        if y==7: return 'ld a,(%04X)'%(g(1)|g(2)<<8),3
    if z==3:
        if y==0: return 'jp %04X'%(g(1)|g(2)<<8),3
        if y==6: return 'di',1
        if y==7: return 'ei',1
    if z==4 and y<4: return 'call %s,%04X'%(CC[y],g(1)|g(2)<<8),3
    if z==5:
        if y&1==0: return 'push '+RP2[y>>1],1
        if y==1: return 'call %04X'%(g(1)|g(2)<<8),3
    if z==6: return ALU[y]+'%02X'%g(1),2
    if z==7: return 'rst %02X'%(y*8),1
    return 'db %02X'%o,1
def run(rom,start,end,bank_base=None):
    off=start
    while off<end:
        t,l=dis(rom,off,addr=(off if off<0x4000 else 0x4000+(off&0x3FFF)))
        print('%05X: %-12s %s'%(off,rom[off:off+l].hex(' '),t))
        off+=l
if __name__=='__main__':
    rom=open(sys.argv[1],'rb').read()
    run(rom,int(sys.argv[2],16),int(sys.argv[3],16))
