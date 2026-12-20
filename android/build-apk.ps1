$ErrorActionPreference = "Stop"

$JdkBin = "C:\Program Files\Java\jdk-24\bin"
$env:JAVA_HOME = "C:\Program Files\Java\jdk-24"
$env:PATH = "$JdkBin;$env:PATH"

$Keytool = "$JdkBin\keytool.exe"
$Javac = "$JdkBin\javac.exe"
$Jar = "$JdkBin\jar.exe"

$AndroidDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SdkRoot = "C:\Users\Hong Yik\AppData\Local\Android\Sdk"
$BuildTools = "$SdkRoot\build-tools\36.1.0"
$AndroidJar = "$SdkRoot\platforms\android-34\android.jar"

$Aapt2 = "$BuildTools\aapt2.exe"
$D8 = "$BuildTools\d8.bat"
$ZipAlign = "$BuildTools\zipalign.exe"
$ApkSigner = "$BuildTools\apksigner.bat"

$BuildDir = "$AndroidDir\build"
if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
New-Item -ItemType Directory -Force -Path "$BuildDir\gen", "$BuildDir\classes", "$BuildDir\dex" | Out-Null

$Keystore = "$AndroidDir\smartriver-release.jks"
if (-not (Test-Path $Keystore)) {
    Write-Host "Generating release keystore..."
    & $Keytool -genkeypair -keystore $Keystore -alias smartriver -keyalg RSA -keysize 2048 -validity 10000 -storepass smartriver2026 -keypass smartriver2026 -dname "CN=SmartRiver Command, OU=Operations, O=SmartRiver, L=Johor, ST=Johor, C=MY"
    if ($LASTEXITCODE -ne 0) { throw "keytool failed" }
}

Write-Host "1. Compiling resources with aapt2..."
& $Aapt2 compile --dir "$AndroidDir\res" -o "$BuildDir\res.zip"
if ($LASTEXITCODE -ne 0) { throw "aapt2 compile failed" }

Write-Host "2. Linking APK resources & generating R.java..."
& $Aapt2 link -I $AndroidJar --manifest "$AndroidDir\AndroidManifest.xml" -R "$BuildDir\res.zip" --java "$BuildDir\gen" --auto-add-overlay --min-sdk-version 24 --target-sdk-version 34 -o "$BuildDir\unsigned.apk"
if ($LASTEXITCODE -ne 0) { throw "aapt2 link failed" }

Write-Host "3. Compiling Java sources (--release 11)..."
$JavaFiles = @(
    "$BuildDir\gen\com\smartriver\command\R.java"
) + (Get-ChildItem "$AndroidDir\src\com\smartriver\command\*.java" | ForEach-Object { $_.FullName })
& $Javac --release 11 -Xlint:deprecation -cp $AndroidJar -d "$BuildDir\classes" @JavaFiles
if ($LASTEXITCODE -ne 0) { throw "javac failed" }

Write-Host "4. Converting bytecode to DEX with d8..."
$ClassFiles = Get-ChildItem "$BuildDir\classes\com\smartriver\command\*.class" | ForEach-Object { $_.FullName }
& $D8 --min-api 24 --lib $AndroidJar --output "$BuildDir\dex" @ClassFiles
if ($LASTEXITCODE -ne 0) { throw "d8 failed" }

Write-Host "5. Packaging classes.dex into unsigned APK..."
& $Jar uf "$BuildDir\unsigned.apk" -C "$BuildDir\dex" classes.dex
if ($LASTEXITCODE -ne 0) { throw "jar uf failed" }

Write-Host "6. Aligning APK with zipalign..."
& $ZipAlign -f -p 4 "$BuildDir\unsigned.apk" "$BuildDir\aligned.apk"
if ($LASTEXITCODE -ne 0) { throw "zipalign failed" }

$OutApk = "$AndroidDir\SmartRiver.apk"
Write-Host "7. Signing APK (v1 + v2 + v3)..."
& $ApkSigner sign --ks $Keystore --ks-key-alias smartriver --ks-pass pass:smartriver2026 --key-pass pass:smartriver2026 --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true --out $OutApk "$BuildDir\aligned.apk"
if ($LASTEXITCODE -ne 0) { throw "apksigner sign failed" }

Write-Host "8. Verifying APK signature & badging..."
& $ApkSigner verify --verbose --print-certs $OutApk
if ($LASTEXITCODE -ne 0) { throw "apksigner verify failed" }
& $Aapt2 dump badging $OutApk | Select-String -Pattern "package:|sdkVersion|targetSdkVersion|uses-permission:|application-label:|launchable-activity:"

$Len = (Get-Item $OutApk).Length
Write-Host "SUCCESS: Built $OutApk ($Len bytes)"
