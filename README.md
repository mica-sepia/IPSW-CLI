# IPSW-CLI

### Overview:
IPSW-CLI is a Python-Based command-line tool for searching, checking singed status, verifying integrity and downloading Apple firmware restore files (.ipsw) and Over-The-Air updates (.ota) easier.

---

### Key Features:
- **Device & Category Filtering**: Search by category (iPhone, iPad, Mac, etc.) or device model keyword.
- **Package Options**: Support for both standard IPSW restore images and lightweight OTA update packages.
- **Beta Build Support**: Toggle option to include or exclude developer and public beta builds
- **Resumable Downloads**: Automatically resumes interrupted downloads using HTTP Range headers.
- **Checksum Verification**: Computes SHA-1 hashes post-download to  guarentee file integrity.
- **System Notifcations**: Desktop Alerts (macOS and Windows) when downloads complete.
- **Download History**: Saves completed download records locally to `history.json`

---

### Usage & Setup Instructions

**Prerequisites**: Python 3.8+ installed.\
**Installation**: Run `git clone https://github.com/mica-sepia/IPSW-CLI.git` then execute `install.bat` (Windows) or `./install.sh` (macOS/Linux) to setup dependancies\
**Running**: Run `main.py` and follow the prompts on screen to choose devices, filter firmware and download
