param([string]$n)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$i = New-Object System.Drawing.Bitmap $b.Width, $b.Height; $g = [System.Drawing.Graphics]::FromImage($i)
$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size); New-Item -ItemType Directory -Force C:\fotos | Out-Null; $i.Save("C:\fotos\$n.png"); "foto $n $($b.Width)x$($b.Height)"
