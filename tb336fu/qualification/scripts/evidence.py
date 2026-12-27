"""Run from qualification/ with private Phase 1.6 work directory as argument."""
import csv, hashlib, re, struct, sys
from pathlib import Path
from xml.etree import ElementTree as ET

logs = Path('logs')
private = Path(sys.argv[1])
files = {}
for line in (logs/'package.txt').read_text().splitlines():
    name, size, sha = line.split()
    data = (private/('inspect-'+name)).read_bytes()
    if len(data) != int(size) or hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(name)
    files[name] = data
    print('MATCH', name)
xml = ET.fromstring(files['flash.xml'])
for k in ('project','dagent','scatter','build_time'):
    print(k, xml.findtext(k))
for usb in ET.fromstring(files['usb_settings.xml']):
    print(usb.get('name'), usb.get('vid'), usb.get('pid'))
for token in [b'SPFlashToolV6.exe', b'da.auth', b'firmware-upgrade']:
    print(token.decode(), token in files['Rescue.cmd'])
for name in sorted(files):
    if 'scatter' in name:
        print(name, 'plaintext partition_name', b'partition_name' in files[name])
for marker in (b'linux,initrd-start', b'linux,initrd-end', b'mblock_info',
               b'setup_mem_property_use_mblock_info', b'/reserved-memory',
               b'ramoops.mem_address',b'mblock-reserved-memory is appended'):
    print(marker.decode(), hex(files['lk.img'].index(marker)))
sup = files['super_empty.img']
print('LP geometry', struct.unpack_from('<III',sup,40))
lp = struct.unpack_from('<Q',sup,5240)[0]
live = (logs/'live.txt').read_text()
if live.count(f'  Size: {lp} bytes') != 2 or sup[5248:5253] != b'super':
    raise ValueError('LP mismatch')
print('LP super bytes',lp)
sizes = {a:int(c) for a,b,c,d in (x.split() for x in (logs/'factory.txt').read_text().splitlines())}
top = (logs/'topology.txt').read_text()
luns = {a:b for a,b in re.findall(r'/sys/block/(sd.) .*?/0:0:0:(\d+)/block/',top)}
with open('partition-geometry.csv','w',newline='') as out:
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow('name,node,ufs_lun,start_lba,physical_bytes,package_file,file_bytes,lp_declared_bytes'.split(','))
    for node,lun in sorted(luns.items()):
        writer.writerow(['UFS',node,lun,'NA','UNKNOWN','','',''])
    for name,node in re.findall(r'^node (\w+) (\w+)$',live,re.M):
        key = re.sub('_[ab]$','',name)
        img = {'preloader':'preloader_sycamore_row_wifi.bin','super':'super_empty.img'}.get(key,key+'.img')
        target = dict(re.findall(r'/dev/block/(mmcblk\w+) /dev/block/(sd.)',top)).get(node,node)
        writer.writerow([name,node,luns[target[:3]],'UNKNOWN','UNKNOWN',img if img in sizes or key=='super' else '',
                         sizes.get(img,len(sup) if key=='super' else ''),lp if key=='super' else ''])
for mb in [8,12,15]:
    print('conditional MiB init',mb,'total',128+mb,'before overhead, spare',140-128-mb)
