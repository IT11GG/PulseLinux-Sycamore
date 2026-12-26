#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import json,os,pathlib,re,subprocess
w=pathlib.Path(os.environ.get('W','/var/tmp/pulse-tb336fu-2a'))
root=pathlib.Path(__file__).resolve().parents[1]
stock=json.loads((root/'hardware/stock.json').read_text())
dt=w/'schema/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dtb'
def read(*args): return subprocess.check_output(['fdtget',*args],text=True).strip()
def val(path,name): return list(map(int,read('-t','u',dt,path,name).split()))
def need(test,name):
    if not test: raise ValueError(name)
    print('PASS',name)
signals=stock['signals']
mmc='/soc/mmc@11240000'
panel='/soc/dsi@14017000/panel@0'
touch='/soc/spi@11013000/touchscreen@0'
gpu='/soc/gpu@13000000'
for path in (mmc,panel,touch,gpu,'/soc/ufshci@112b0000','/soc/performance-controller@11bc10',
             '/soc/spmi@1c804000','/thermal-zones','/soc/thermal-sensor@10315000','/soc/thermal-sensor@10316000'):
    need(read(dt,path,'status')=='disabled',path)
need(not any(n.split('@')[0]=='memory' for n in read('-l',dt,'/').splitlines()),'no declared RAM bank')
need(val(mmc,'bus-width')==signals[mmc]['bus-width']==[4] and
     val(mmc,'cd-gpios')[1:]==signals[mmc]['cd-gpios'][1:],'SD width, detection')
for prop in ['bias-gpios','reset-gpios','pm-enable-gpios']:
    actual=val(panel,prop)
    expected=signals['/soc/dsi@14017000/panel1@0'][prop]
    need([n for i,n in enumerate(actual) if i%3]==[n for i,n in enumerate(expected) if i%3],prop)
t=signals['/soc/spi3@11013000/touch@0']
need(val(touch,'spi-max-frequency')==t['spi-max-frequency'] and
     [val(touch,'touchscreen-size-'+axis)[0] for axis in 'xy']==t['himax,panel-coords'][1::2]
     and read(dt,touch,'firmware-name')=='himax_boe_fw.bin','Himax input geometry and firmware')
g=signals['/soc/mali@13000000']
need(val(gpu,'reg')==g['reg'] and val(gpu,'interrupts')[1::4]==[g['interrupts'][i] for i in (9,5,1,13)],'GPU MMIO and JOB/MMU/GPU/EVENT')
need('operating-points-v2' not in read('-p',dt,gpu).split(),'GPU DVFS gated')
soc=(w/'kernel/arch/arm64/boot/dts/mediatek/mt6835.dtsi').read_text()
pairs=re.findall(r'opp-hz = /bits/ 64 <(\d+)>;\s*opp-microvolt = <(\d+)>;',soc)
need(len(pairs)==7 and all(stock['gpu_hz_uv'][hz]==int(uv) for hz,uv in pairs),'seven donor OPP pairs also in .321')
rails={v[0]:v for v in stock['rails'].values()}
for key,name in [('gpufreq:_vgpu','3_vbuck3'),('gpufreq:_vsram','mt6377_vsram_others'),
                 ('mmc@11240000:vmmc','mt6377_vmch_eint_low'),('mmc@11240000:vqmmc','mt6377_vmc'),
                 ('ufshci@112b0000:vcc','mt6377_vemc')]:
    need(stock['rails'][stock['supplies']['/soc/'+key+'-supply']]==rails[name],key)
need(sorted(stock['trips'].values())==[['critical',113500,2000],['passive',85000,2000]],'stock trip semantics')
need(len(stock['zones'])==33 and stock['zones']['gpu2']!=stock['zones']['soc_max'],'sensor separation')
mode=(w/'kernel/drivers/gpu/drm/panel/panel-himax-hx83102.c').read_text().split('boe_sycamore_mode = {')[1].split('};')[0]
def field(key):
    expr=re.search(r'\.'+key+r' = ([0-9 +]+),',mode)[1]
    return sum(map(int,expr.split('+')))
hz=field('clock')*1000/(field('htotal')*field('vtotal'))
need((field('hdisplay'),field('vdisplay'),round(hz))==(1600,2560,90),'donor panel geometry, candidate Hz %.3f'%hz)
print('NO BOOT: address map, panel sequence, thermal calibration and rail control unresolved')
cfg=(w/'tb336fu_development/.config').read_text().splitlines()
need(all('CONFIG_'+key+'=y' in cfg for key in ('DRM_MEDIATEK','DRM_PANFROST','MTK_IOMMU',
    'MTK_LVTS_THERMAL','DEVFREQ_THERMAL','MTK_SCPSYS_PM_DOMAINS')),'DRM/IOMMU/thermal dependencies')
need(val(gpu,'clocks')==val('/soc/clock-controller@13fbf000','phandle')+[0],'MFGCFG BG3D gate')
pd=val(gpu,'power-domains')
need(len(pd)==4 and pd[0]==pd[2] and pd[1::2]==[15,16] and
     read(dt,gpu,'power-domain-names')=='core0 core1','MFG2 and MFG3')
need(read(dt,gpu,'compatible').split()[0]=='mediatek,mt6835-mali','MT6835 match')
for i in range(2):
    base='/thermal-zones/gpu%d-thermal'%i
    need(val(base+'/trips/trip-alert','temperature')==[85000] and
         val(base+'/cooling-maps/map0','cooling-device')[0]==val(gpu,'phandle')[0],
         'dormant cooling map '+str(i))
