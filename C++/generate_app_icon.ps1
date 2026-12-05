$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$assets = Join-Path $root "assets"
New-Item -ItemType Directory -Force $assets | Out-Null
$drawingAssembly = Join-Path $PSHOME "System.Drawing.Common.dll"
if (-not (Test-Path $drawingAssembly)) { throw "System.Drawing.Common.dll was not found." }
Add-Type -Path $drawingAssembly
$source = @"
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
public static class TwitchFarmingIconBuilder
{
    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool DestroyIcon(IntPtr handle);
    public static void Create(string destination)
    {
        using (var bitmap = new Bitmap(256, 256, PixelFormat.Format32bppArgb))
        using (var graphics = Graphics.FromImage(bitmap))
        using (var purple = new SolidBrush(Color.FromArgb(145, 70, 255)))
        using (var white = new SolidBrush(Color.White))
        {
            graphics.SmoothingMode = SmoothingMode.AntiAlias;
            graphics.Clear(Color.Transparent);
            using (var rounded = new GraphicsPath())
            {
                rounded.AddArc(16, 16, 110, 110, 180, 90);
                rounded.AddArc(130, 16, 110, 110, 270, 90);
                rounded.AddArc(130, 130, 110, 110, 0, 90);
                rounded.AddArc(16, 130, 110, 110, 90, 90);
                rounded.CloseFigure();
                graphics.FillPath(purple, rounded);
            }
            graphics.FillPolygon(white, new[] {
                new PointF(92.5f, 75.25f), new PointF(68.75f, 97.75f),
                new PointF(68.75f, 178.75f), new PointF(97.25f, 178.75f),
                new PointF(97.25f, 201.25f), new PointF(121, 178.75f),
                new PointF(140, 178.75f), new PointF(182.75f, 138.25f),
                new PointF(182.75f, 75.25f)
            });
            graphics.FillPolygon(purple, new[] {
                new PointF(173.25f, 133.75f), new PointF(154.25f, 151.75f),
                new PointF(135.25f, 151.75f), new PointF(118.5f, 167.5f),
                new PointF(118.5f, 151.75f), new PointF(97.25f, 151.75f),
                new PointF(97.25f, 84.25f), new PointF(173.25f, 84.25f)
            });
            graphics.FillRectangle(purple, 149.5f, 100.75f, 9.5f, 27f);
            graphics.FillRectangle(purple, 123.25f, 100.75f, 9.75f, 27f);
            IntPtr handle = bitmap.GetHicon();
            try
            {
                using (var icon = Icon.FromHandle(handle))
                using (var stream = File.Create(destination))
                    icon.Save(stream);
            }
            finally
            {
                DestroyIcon(handle);
            }
        }
    }
}
"@
Add-Type -TypeDefinition $source -ReferencedAssemblies @($drawingAssembly)
[TwitchFarmingIconBuilder]::Create((Join-Path $assets "app.ico"))
