# HelloWorld – Rayna Mhanna

**Rayna Mhanna · AUB ID 202404585 · EECE 435L Software Tools Lab – Lab 11 (Configuration and Deployment Tools)**

A minimal "Hello, World" application, packaged as an **MSI** for Windows (WiX Toolset) and a **DEB** for Debian-based Linux (dpkg-deb). It prints:

```
Hello, World from Rayna_Mhanna!
```

## Source files
| File | Platform | Language |
|---|---|---|
| `src/helloworld.cpp` | Windows (MSI) | C++ |
| `src/helloworld.c` | Linux (DEB) | C |
| `src/helloworld.cs` | Windows fallback | C# |

## Compile and run

### Windows – C++ (Visual Studio / MSVC)
Open the *x64 Native Tools Command Prompt for VS 2022* (or run `vcvars64.bat`), then:
```
cl /EHsc /MT /O2 src\helloworld.cpp /Fe:build\helloworld.exe
build\helloworld.exe
```

### Windows – C# fallback (built-in .NET Framework compiler)
```
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /out:build\helloworld.exe src\helloworld.cs
build\helloworld.exe
```

### Linux – C (gcc)
```
gcc -o helloworld src/helloworld.c
./helloworld
```

## Build the packages

### MSI (WiX Toolset v3.14)
```
candle -arch x64 packaging\Product.wxs -out build\Product.wixobj
light build\Product.wixobj -out helloworld_Rayna_Mhanna.msi
msiexec /i helloworld_Rayna_Mhanna.msi /qb
```

### DEB (dpkg-deb)
```
mkdir -p helloworld_Rayna_Mhanna/DEBIAN helloworld_Rayna_Mhanna/usr/local/bin helloworld_Rayna_Mhanna/usr/share/doc/helloworld-rayna-mhanna
cp helloworld helloworld_Rayna_Mhanna/usr/local/bin/
cp README.md user_guide.txt helloworld_Rayna_Mhanna/usr/share/doc/helloworld-rayna-mhanna/
cp control helloworld_Rayna_Mhanna/DEBIAN/control
dpkg -b helloworld_Rayna_Mhanna
sudo dpkg -i helloworld_Rayna_Mhanna.deb
helloworld
```

See `user_guide.txt` for install / run / uninstall instructions.

## Lab 11 submission
All deliverables (MSI, DEB, source.zip, control file) and the screenshots with the discussion are in **[REPORT.md](REPORT.md)**.
