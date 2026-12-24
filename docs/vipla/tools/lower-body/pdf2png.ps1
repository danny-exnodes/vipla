param([string]$pdf,[string]$out,[int]$width=2000,[string]$pages="")
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$asOp=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
$asAct=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and !$_.IsGenericMethod -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'})[0]
function Aw($t,$r){$k=$asOp.MakeGenericMethod($r).Invoke($null,@($t));$k.Wait()|Out-Null;$k.Result}
$f=Aw ([Windows.Storage.StorageFile]::GetFileFromPathAsync($pdf)) ([Windows.Storage.StorageFile])
$d=Aw ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($f)) ([Windows.Data.Pdf.PdfDocument])
New-Item -ItemType Directory -Force $out|Out-Null
$want=if($pages){$pages.Split(',')|%{[int]$_}}else{1..$d.PageCount}
foreach($i in $want){
 $p=$d.GetPage($i-1);$s=New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
 $o=New-Object Windows.Data.Pdf.PdfPageRenderOptions;$o.DestinationWidth=$width
 $asAct.Invoke($null,@($p.RenderToStreamAsync($s,$o))).Wait()|Out-Null
 $st=[System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($s);$fs=[IO.File]::Create((Join-Path $out ("p{0:d2}.png" -f $i)));$st.CopyTo($fs);$fs.Close();$s.Dispose();$p.Dispose()
}
"pages $($d.PageCount)"
