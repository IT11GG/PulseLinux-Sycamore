"""Compile the actual creation/legacy record code with controlled host stubs."""
import os, subprocess, tempfile
from pathlib import Path

src=Path(os.environ['W'])/'phase2c/clean/gen4m'
init=(src/'os/linux/gl_init.c').read_text()
kal=(src/'os/linux/gl_kal.c').read_text()
for comp in ('rHaltComp','rHifHaltComp','rRxHaltComp'):
    end=kal.split('complete(&prGlueInfo->'+comp+');',1)[1].lstrip()
    if not end.startswith('return 0;'):
        raise ValueError('access after completion: '+comp)
workers=init[init.index('static int pulseStartWorkers('):init.index('static int32_t wlanOnPreNetRegister(')]
sta=(src/'include/wlan_oid.h').read_text().split('struct TXBF_PFMU_STA_INFO {',1)[1].split('};',1)[0]
legacy=(src/'include/wsys_cmd_handler_fw.h').read_text().split('struct CMD_UPDATE_STA_RECORD {',1)[1].split('uint16_t   u2PfmuId;',1)[1].split('uint8_t    ucMlrMode;',1)[0]
body=(src/'mgmt/cnm_mem.c').read_text().split('if (prTxBfPfmuStaInfo) {',1)[1].split('\n\t}',1)[0]
code=r'''
#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
#define BIT(n) (1U<<(n))
#define FALSE 0
#define IS_ERR(p) (!(p))
struct task_struct { int live; };
struct GLUE_INFO {
 int fgRxTaskReady, rHaltComp, rHifHaltComp, rRxHaltComp;
 struct task_struct *main_thread, *hif_thread, *rx_thread;
};
static int fail,created,woke,stopped;
static struct task_struct tasks[3];
static struct task_struct *create(void) {
 if (++created==fail) return NULL;
 return &tasks[created-1];
}
#define kthread_create(fn,arg,name) create()
#define kthread_stop(t) do {assert((t) && !(t)->live); stopped++;} while(0)
#define wake_up_process(t) do {assert(t); (t)->live=1; woke++;} while(0)
#define complete(c) (++*(c))
#define reinit_completion(c) (*(c)=0)
''' + workers + '''
struct src {''' + sta + '''};
struct dst { uint16_t u2PfmuId;''' + legacy + ''' uint8_t guard[16]; };
static void map(struct dst *prCmdContent, struct src *prTxBfPfmuStaInfo) {
''' + body + r'''
}
int main(void) {
 int n=CFG_SUPPORT_MULTITHREAD ? 3 : 1;
 for (fail=0;fail<=n;fail++) {
    struct GLUE_INFO g={.fgRxTaskReady=1,.rHaltComp=3};
    created=woke=stopped=0;
    memset(tasks,0,sizeof(tasks));
    int rc=pulseStartWorkers(&g);
    assert(!g.fgRxTaskReady);
    if (fail) {
        assert(rc==-ENOMEM && stopped==fail-1 && woke==0);
        assert(!g.main_thread && !g.hif_thread && !g.rx_thread);
        assert(g.rHaltComp==1);
        if(n==3) assert(g.rHifHaltComp==1 && g.rRxHaltComp==1);
    } else assert(rc==0 && !g.rHaltComp && woke==n && !stopped);
 }
 struct src s;
 struct dst d;
 memset(&s,0xff,sizeof(s)); memset(&d,0,sizeof(d));
 s.uciBfTimeOut=42; s.uciBfNrow=17; s.u1TxBfCap=2;
 map(&d,&s);
 assert(sizeof(s)==42 && (char *)d.guard-(char *)&d==30);
 assert(d.uciBfTimeOut==42 && d.uciBfNrow==17 && !d.fgETxBfCap);
 for(int i=0;i<16;i++) assert(!d.guard[i]);
 s.u1TxBfCap=1; map(&d,&s); assert(d.fgETxBfCap==1);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary=Path(tmp)/'test'
    for multi in (0,1):
        subprocess.run(['gcc','-O1','-no-pie','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all',f'-DCFG_SUPPORT_MULTITHREAD={multi}',
                        '-x','c','-','-o',binary],input=code.encode(),check=True)
        subprocess.run([binary],check=True)
print('PASS 1/3 workers, all creation failures, completion ordering and legacy PFMU guard')

# Check the delivered module as well as the extracted logic. Keep FORTIFY enabled.
module=src/'wlan_drv_gen4m_6835.ko'
imports=subprocess.check_output(['llvm-nm','-u',module],text=True)
for line in imports.splitlines():
    if 'overflow_field' in line or 'overflow2_field' in line:
        raise ValueError('regressed FORTIFY diagnostic: '+line)
print('PASS gen4m no FORTIFY field overflow imports')
