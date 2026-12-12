Settlers II 10th Anniversary map generator (s2mapgen) - Windows
================================================================

1. WINDOWS WARNS ABOUT THE DOWNLOAD (SmartScreen / "Internet" flag)
   The program is not code-signed yet, and files downloaded from the Internet carry a
   "Mark of the Web". Windows therefore shows "Windows protected your PC". The program is safe
   to use if you downloaded it from the project's GitHub releases page; you can check the
   download against SHA256SUMS (PowerShell: Get-FileHash .\<file>.zip -Algorithm SHA256).

   Easiest: unblock the ZIP *before* unpacking it
     - right-click the .zip file -> Properties -> tick "Unblock" -> OK, then unpack it.
   Already unpacked?
     - PowerShell, in the unpacked folder:   Unblock-File .\s2mapgen.exe
   Or, when the blue warning appears:
     - click "More info" -> "Run anyway".

2. START
   Double-click s2mapgen.exe (keep the console window open while you work). Your browser opens
   the generator. Administrator rights are NOT needed.

3. WHERE THE MAPS GO
   "Export map" saves the .s2m and .bmp into Documents\S2\maps (follows a redirected or
   OneDrive Documents folder; you can change the folder in the page). "Download map (.zip)" saves
   a zip in your Downloads folder - copy the two files to Documents\S2\maps yourself.
   If saving into Documents says "access denied": Windows Security -> Virus & threat protection ->
   Ransomware protection -> Controlled folder access -> allow s2mapgen.exe, or choose another folder.

More: README.md. Problems, test reports and ideas: the Issues page of the project
(https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator). Unofficial fan project, not
affiliated with the owners of The Settlers.
