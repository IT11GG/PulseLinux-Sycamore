param([Parameter(Mandatory)][string]$File)
$ErrorActionPreference="Stop"
$f=Get-Item -LiteralPath $File
foreach($line in Get-Content -LiteralPath $f.FullName -Stream Zone.Identifier -ErrorAction SilentlyContinue){
 if($line -match '^(HostUrl|ReferrerUrl)=(https://[^?]+)'){
  $u=[uri]$Matches[2]
  "$($Matches[1]) $($u.Host) $($u.Segments[-1])"
 }
}
$s=Get-AuthenticodeSignature -LiteralPath $f.FullName
"$($f.Name) $($f.Length) $($f.VersionInfo.FileVersion) $($f.VersionInfo.ProductVersion)"
(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash
"Authenticode $($s.Status)"
foreach($c in @($s.SignerCertificate,$s.TimeStamperCertificate)){
 $c.Subject
 $c.Issuer
 $c.Thumbprint
 $c.NotBefore.ToUniversalTime().ToString('o')
 $c.NotAfter.ToUniversalTime().ToString('o')
}
if($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch '^CN=Lenovo, O=Lenovo,'){throw 'Unexpected signature'}
Add-Type -AssemblyName System.Security
$r=[IO.BinaryReader]::new($f.OpenRead())
try {
 $r.BaseStream.Position=60
 $r.BaseStream.Position=$r.ReadUInt32()+24
 $delta=switch($r.ReadUInt16()){267 {96} 523 {112} default {throw 'PE'}}
 $r.BaseStream.Position+=$delta+30
 $r.BaseStream.Position=$r.ReadUInt32()
 $len=$r.ReadUInt32()
 $r.BaseStream.Position+=4
 $cms=New-Object System.Security.Cryptography.Pkcs.SignedCms
 $cms.Decode($r.ReadBytes($len-8))
 foreach($a in $cms.SignerInfos[0].UnsignedAttributes){
  "Attribute $($a.Oid.Value)"
  if($a.Oid.Value -eq '1.3.6.1.4.1.311.3.3.1'){
   $ts=New-Object System.Security.Cryptography.Pkcs.SignedCms
   $ts.Decode($a.Values[0].RawData)
   $ts.CheckSignature($true)
   if($ts.SignerInfos[0].Certificate.Thumbprint -ne $s.TimeStamperCertificate.Thumbprint){throw 'Timestamp signer mismatch'}
   $t=[Text.Encoding]::ASCII.GetString($ts.ContentInfo.Content)
   if($t -notmatch '(\d{14})(\.\d+)?Z'){throw 'Timestamp missing'}
   "RFC3161 UTC $($Matches[0])"
  }
 }
} finally {$r.Dispose()}
