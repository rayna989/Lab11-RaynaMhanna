# Lab 11 – Configuration and Deployment Tools

**Rayna Mhanna · AUB ID 202404585 · EECE 435L Software Tools Lab, Fall 2026-2027**

## Deliverables in this repository
| Required | File |
|---|---|
| MSI file | [`helloworld_Rayna_Mhanna.msi`](helloworld_Rayna_Mhanna.msi) |
| Debian file | [`helloworld_Rayna_Mhanna.deb`](helloworld_Rayna_Mhanna.deb) |
| Source code | [`source.zip`](source.zip) (also unzipped in `src/`, `docs/`, `packaging/`) |
| README (compile + run) | [`docs/README.md`](docs/README.md) |
| Debian control file | [`packaging/control`](packaging/control) |
| WiX source of the MSI | [`packaging/Product.wxs`](packaging/Product.wxs) |
| Screenshots | [`screenshots/`](screenshots) – all shown below |

Windows app language: **C++ (MSVC)**. Linux app: **C (gcc)**. Both print `Hello, World from Rayna_Mhanna!`.

---
## Part 2 – MSI package on Windows (WiX Toolset)
### Preparing the software
**Part 2.1 - Compile the Windows app [C++ (MSVC)]**

![01_win_compile_1.png](screenshots/01_win_compile_1.png)

### Creating the MSI package (MSI creation tool: WiX Toolset v3.14)
**Part 2.2 - Build the MSI with the WiX Toolset (candle + light)**

![02_wix_build_1.png](screenshots/02_wix_build_1.png)

**Part 2.2 - WiX source: directories, features and components**

![03_wix_source_1.png](screenshots/03_wix_source_1.png)

![03_wix_source_2.png](screenshots/03_wix_source_2.png)

![03_wix_source_3.png](screenshots/03_wix_source_3.png)

### MSI metadata
**Part 2.3 - MSI package metadata (read from the .msi database)**

![04_msi_metadata_1.png](screenshots/04_msi_metadata_1.png)

![04_msi_metadata_2.png](screenshots/04_msi_metadata_2.png)

### Installing the MSI (`msiexec /i helloworld_Rayna_Mhanna.msi /qb`)
**Part 2.4 - msiexec /i ... /qb running**

![05_msi_install_frame_01.png](screenshots/05_msi_install_frame_01.png)

![05_msi_install_frame_05.png](screenshots/05_msi_install_frame_05.png)

![05_msi_install_frame_09.png](screenshots/05_msi_install_frame_09.png)

![05_msi_install_frame_13.png](screenshots/05_msi_install_frame_13.png)

**Part 2.4 - Install the MSI with msiexec**

![06_msi_install_1.png](screenshots/06_msi_install_1.png)

### Installed application: running it + Add/Remove Programs
**Part 2.5 - Run the installed app + Add/Remove Programs entry**

![07_msi_verify_1.png](screenshots/07_msi_verify_1.png)

**Part 2.5 - Programs and Features (Control Panel)**

![08_programs_and_features.png](screenshots/08_programs_and_features.png)


**Discussion – components of an MSI package.** An MSI is a small relational database that Windows Installer reads to install, repair and remove software.
- **Product / Package** – identity of the software (ProductName *HelloWorld Rayna Mhanna*, Manufacturer, Version 1.0.0.0, ProductCode, and an UpgradeCode that stays the same across versions so `MajorUpgrade` can replace older ones). The Package element is the .msi file's summary information (64-bit, per-machine, compressed).
- **Directories** – the target folder tree. `ProgramFiles64Folder` → `HelloWorld_Rayna_Mhanna` → `docs`, i.e. `C:\Program Files\HelloWorld_Rayna_Mhanna\`.
- **Components** – the smallest unit Windows Installer installs and tracks; each has a GUID and one key file: `HelloWorldExe` (helloworld.exe), `ReadmeDoc` (README.md), `UserGuideDoc` (user_guide.txt). Reference counting per component is what makes clean uninstall and repair possible.
- **Features** – what the user sees and chooses to install; they group components: *ApplicationFeature* (the exe) and *DocumentationFeature* (README + user guide).
- **Media / cabinet** – the files are compressed into a cabinet embedded in the .msi (`MediaTemplate EmbedCab="yes"`), so the package is a single file.
- **ARP properties** – ARPCONTACT, ARPCOMMENTS, ARPHELPLINK fill in the entry shown in Add/Remove Programs.
WiX turns the XML (`Product.wxs`) into this database: `candle` compiles it to a `.wixobj`, `light` links it, runs ICE validation and writes the `.msi`.

---
## Part 3 – DEB package on Debian-based Linux (Debian in WSL)
**Part 3 - Set up Debian (WSL): install gcc and dpkg-dev**

![10_deb_setup_1.png](screenshots/10_deb_setup_1.png)

### Preparing the software
**Part 3.1 - Compile the Linux app with gcc**

![11_deb_compile_1.png](screenshots/11_deb_compile_1.png)

### Creating the DEB package
**Part 3.2 - Package directory structure + control file**

![12_deb_structure_1.png](screenshots/12_deb_structure_1.png)

**Part 3.2 - Build the .deb with dpkg -b**

![13_deb_build_1.png](screenshots/13_deb_build_1.png)

### Package metadata verification
**Part 3.2 - Package metadata and contents**

![14_deb_info_1.png](screenshots/14_deb_info_1.png)

### Installing and running
**Part 3.3 - Install the .deb with dpkg -i**

![15_deb_install_1.png](screenshots/15_deb_install_1.png)

**Part 3.3 - Verify the installed package and run it**

![16_deb_verify_1.png](screenshots/16_deb_verify_1.png)


**Discussion – structure of a DEB package and the control file.** A `.deb` is an `ar` archive containing three members: `debian-binary` (format version 2.0), `control.tar` (package metadata and maintainer scripts – everything from the `DEBIAN/` folder) and `data.tar` (the files to install, laid out exactly as they will appear under `/`).
- `helloworld_Rayna_Mhanna/usr/local/bin/helloworld` → installed as `/usr/local/bin/helloworld` (on the PATH, so `helloworld` runs from anywhere).
- `helloworld_Rayna_Mhanna/usr/share/doc/helloworld-rayna-mhanna/` → README.md and user_guide.txt (help files).
- `helloworld_Rayna_Mhanna/DEBIAN/control` → metadata, not installed as a file.

The **control file** tells dpkg/apt what the package is: `Package` (unique lowercase name used by `dpkg -l`, `dpkg -r`), `Version` (used to decide upgrades), `Section` and `Priority` (classification), `Architecture` (amd64 – the binary is x86-64 machine code), `Maintainer` (who is responsible) and `Description` (short summary + indented long description). It could also list `Depends:` so apt installs required libraries first. `dpkg -b` builds the archive from the folder, `dpkg-deb -I` prints this metadata, `dpkg -i` installs it and registers it in the dpkg database, which is why it then shows up in `dpkg -l` and `apt list --installed`.

---
## Conclusion
An installation package bundles the binary, its help files and metadata so the software can be installed, found, upgraded and removed cleanly. On Windows, the WiX Toolset describes the install as XML (directories → components → features) and produces an MSI database that Windows Installer executes and registers in Add/Remove Programs. On Debian-based Linux, `dpkg -b` packs a folder that mirrors the target file system plus a `DEBIAN/control` metadata file into a `.deb`, which `dpkg -i` installs and records in the package database. (Part 4, RPM, is optional and was not done; it would use the same binary with a SPEC file and `rpmbuild`.)
