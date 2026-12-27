"""Compile the patched gen4m checks with host-only DMA and RX fixtures."""
import os,subprocess,tempfile
from pathlib import Path
src=Path(os.environ['W'])/'phase2c/clean/gen4m'
pdma=src/'os/linux/hif/common'
mem=(pdma/'hif_mem.c').read_text()
hdr=(src/'include/nic/nic_rx.h').read_text()
nic=(src/'nic/nic_rx.c').read_text().split('void nicRxProcessRxReport(',1)[1]
tx=(pdma/'hal_pdma.c').read_text().split('enum ENUM_CMD_TX_RESULT halWpdmaWriteCmd(',1)[1].split('unlock:',1)[0]
if 'ret = FALSE;' in tx or tx.count('CMD_TX_RESULT_FAILED')<4:
    raise SystemExit('TX failure status')
def section(s,a,b):
    start=s.index(a)
    return s[start:s.index(b,start)]
c=r'''
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#include <stdlib.h>
#define BIT(x) (1U<<(x))
#define BITS(a,b) ((UINT32_MAX>>(31-(b))) & (UINT32_MAX<<(a)))
#define DBGLOG(...)
struct GL_HIF_INFO;
struct RTMP_DMABUF { void *AllocVa; unsigned AllocPa,AllocSize; };
struct RTMP_DMACB { struct RTMP_DMABUF DmaBuf; unsigned PacketPa; };
struct SW_RFB { void *pucRecvBuff; uint16_t u2RxByteCount; };
'''
c+=section(mem,'#define HAL_TX_CMD_BUFF_SIZE','\n')+'\n'
c+=section(mem,'bool halCopyPathCopyCmd(','bool halCopyPathCopyEvent(')
c+=section(hdr,'#define RX_RPT_HDR_LEN','#define RX_RPT_RXV_TYPE_CRXV2_VLD_SHIFT')+section(hdr,'#define RX_RPT_RXV_TYPE_CRXV2_VLD_SHIFT','\n')+'\n'
c+=section(hdr,'struct HW_MAC_RX_RPT_BLK {','struct SW_RFB {')
c+=section(hdr,'#define RX_RPT_GET_RX_BYTE_COUNT','RX_RPT_RXV_TYPE_CRXV2_VLD_SHIFT)')+'RX_RPT_RXV_TYPE_CRXV2_VLD_SHIFT)\n'
c+='''static int parse(struct SW_RFB *prSwRfb) {
 struct HW_MAC_RX_REPORT *prRxRpt;
 uint16_t u2RxByteCntHw,u2RxByteCntSw,u2PRXVCnt;
 unsigned u4RxvOfst;
'''
c+=section(nic,'if (!prSwRfb ||','prSwRfb->ucStaRecIdx =').replace('return;','return 0;')
c+=r'''
 (void)u2PRXVCnt;
 return u4RxvOfst==88;
}
int main(void) {
 struct SW_RFB r={0};
 assert(!parse(NULL) && !parse(&r));
 for(unsigned n=0;n<88;n++) {
   r.pucRecvBuff=calloc(1,n+1);
   r.u2RxByteCount=n;
   assert(!parse(&r)); free(r.pucRecvBuff);
 }
 uint32_t buf[66]={0};
 r.pucRecvBuff=buf;
 for(unsigned flags=0;flags<16;flags++){
   unsigned n=88+4*((flags&1?18:0)+(flags&2?2:0)+(flags&4?4:0)+(flags&8?20:0));
   r.u2RxByteCount=n; buf[0]=n; buf[20]=flags<<16;
   assert(!parse(&r)); buf[0]|=BIT(25); assert(parse(&r));
   r.u2RxByteCount--; assert(!parse(&r));
   r.u2RxByteCount=n; buf[0]--; assert(!parse(&r));
 }
 unsigned char dst[4097]={0},data[4096]={1};
 struct RTMP_DMACB cell={{dst,7,4096},0};
 assert(halCopyPathCopyCmd(NULL,&cell,NULL,data,4095,data,1));
 assert(dst[4095]==1 && !dst[4096] && cell.PacketPa==7);
 assert(!halCopyPathCopyCmd(NULL,&cell,NULL,data,4095,data,2));
 assert(!halCopyPathCopyCmd(NULL,&cell,NULL,data,1,NULL,1));
 assert(!halCopyPathCopyCmd(NULL,&cell,NULL,data,UINT32_MAX,data,1));
 cell.DmaBuf.AllocSize=4097;
 assert(!halCopyPathCopyCmd(NULL,&cell,NULL,data,4096,data,1));
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary=Path(tmp)/'radio'
    subprocess.run(['gcc','-O1','-no-pie','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c','-','-o',binary],input=c.encode(),check=True)
    subprocess.run([binary],check=True)
print('PASS RX preflight 0..87, 16 RXV combinations, TX status and copy bounds (ASan/UBSan)')
