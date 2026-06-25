$ip = '192.168.18.38'
$path = 'e:\EagleEye\ps5_disk_result.txt'
"Target: $ip" | Out-File -FilePath $path -Encoding UTF8
"Port,state,banner" | Out-File -FilePath $path -Encoding UTF8 -Append

$ports = @(21,22,23,139,445,515,873,2049,3000,5000,5001,8000,8080,8200,8443,9091,9095,9295)
foreach ($p in $ports) {
    $c = New-Object System.Net.Sockets.TcpClient
    $ar = $c.BeginConnect($ip, $p, $null, $null)
    $ok = $ar.AsyncWaitHandle.WaitOne(350, $false)
    $line = "$p,closed,"
    if ($ok -and $c.Connected) {
        $c.ReceiveTimeout = 400
        $banner = ''
        try {
            $st = $c.GetStream()
            if ($p -in 21,22,23,139) {
                Start-Sleep -Milliseconds 200
                $b = New-Object byte[] 128
                $n = $st.Read($b, 0, 128)
                if ($n -gt 0) { $banner = ([System.Text.Encoding]::ASCII.GetString($b, 0, $n)).Trim() }
            }
        } catch {}
        $b2 = ($banner -replace ',', ';').Replace("`r"," ").Replace("`n"," ")
        $line = "$p,OPEN,$b2"
    }
    $c.Close()
    $line | Out-File -FilePath $path -Encoding UTF8 -Append
}
"DONE" | Out-File -FilePath $path -Encoding UTF8 -Append
