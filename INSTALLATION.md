# AIM — Installation Guide

## Quick Start

Download the appropriate installer for your operating system from the [GitHub Releases](https://github.com/Smit-Kamatnurkar/AIM---AI-Intelligent-Memory/releases) page.

| Platform | Download | Install Method |
|----------|----------|----------------|
| Windows 10/11 (x64) | `AIM-Setup-x64.exe` | Run installer |
| Windows 10/11 (x64) | `AIM-Portable-x64.zip` | Extract & run |
| macOS Apple Silicon | `AIM-macOS-ARM64.dmg` | Open DMG, drag to Applications |
| macOS Intel | `AIM-macOS-x64.dmg` | Open DMG, drag to Applications |
| Linux (x86_64) | `AIM-Linux-x86_64.AppImage` | `chmod +x` and run |
| Linux (Debian/Ubuntu) | `AIM-Linux-x86_64.deb` | `sudo dpkg -i` |

**No separate Python, pip, or dependency installation required.** All installers are self-contained.

---

## System Requirements

### Windows
- Windows 10 (1909+) or Windows 11 (x64)
- ~300 MB disk space for installation
- Additional space for user data (`%USERPROFILE%\.aim\`)

### macOS
- macOS 12.0 (Monterey) or later
- Apple Silicon (ARM64) or Intel (x64)
- ~300 MB disk space
- Gatekeeper: May require right-click → Open on first launch (unsigned builds)

### Linux
- glibc 2.35+ (Ubuntu 22.04+, Debian 12+, Fedora 36+, Arch, etc.)
- x86_64 architecture
- FUSE 2/3 for AppImage (`libfuse2` on Ubuntu/Debian)
- ~300 MB disk space
- System libraries: `libsqlite3-0`, `libssl3`, `libc6`, `zlib1g`

---

## Platform-Specific Instructions

### Windows

#### Installer (`AIM-Setup-x64.exe`)
1. Download the installer
2. Run `AIM-Setup-x64.exe`
3. Follow the setup wizard:
   - Choose installation directory (default: `%LOCALAPPDATA%\AIM`)
   - Optionally add AIM to your PATH (recommended)
   - Optionally create desktop shortcuts
4. Launch from Start Menu: **AIM CLI**, **AIM API Server**, or **AIM MCP Server**

#### Portable (`AIM-Portable-x64.zip`)
1. Download and extract the ZIP
2. Run `aim.exe --help` from the extracted folder
3. To use from anywhere, add the folder to your PATH

#### Uninstall
- Use Windows Settings → Apps → Installed Apps → AIM → Uninstall
- **User data in `%USERPROFILE%\.aim\` is preserved**

---

### macOS

#### DMG Installer (`AIM-macOS-ARM64.dmg` / `AIM-macOS-x64.dmg`)
1. Download the DMG for your architecture
2. Open the DMG (double-click)
3. Drag **AIM.app** to the **Applications** folder
4. Launch from Launchpad, Spotlight, or Applications folder

#### First Launch (Unsigned Builds)
If macOS blocks the app:
1. Right-click **AIM.app** → **Open**
2. Click **Open** in the dialog
3. This is only required once

#### Uninstall
- Drag **AIM.app** from Applications to Trash
- **User data in `~/.aim/` is preserved**

#### Verify Architecture
```bash
# Check your Mac's architecture
uname -m
# arm64 = Apple Silicon (M1/M2/M3)
# x86_64 = Intel
```

---

### Linux

#### AppImage (`AIM-Linux-x86_64.AppImage`)
```bash
# Download and make executable
chmod +x AIM-Linux-x86_64.AppImage

# Run directly
./AIM-Linux-x86_64.AppImage --help

# Optional: Install to system (creates desktop entry)
./AIM-Linux-x86_64.AppImage --appimage-install
```

**Note**: Requires FUSE. On Ubuntu/Debian:
```bash
sudo apt-get install libfuse2
```

#### DEB Package (`AIM-Linux-x86_64.deb`)
```bash
# Install
sudo dpkg -i AIM-Linux-x86_64.deb

# Fix missing dependencies if needed
sudo apt-get install -f

# Run
aim --help
aim-api
aim-mcp
```

#### Uninstall
```bash
# DEB
sudo dpkg -r aim-memory

# AppImage: Delete the file and ~/.local/share/applications/aim.desktop if installed
```

**User data in `~/.aim/` is preserved**

---

## Post-Installation Setup

### 1. Start the API Server
```bash
# Terminal 1: Start the server
aim-api

# Server runs at http://localhost:8000
# API docs: http://localhost:8000/docs
```

### 2. Initialize a Project (CLI)
```bash
# Terminal 2: Create a project
aim project create "My Project" --description "Project description"

# Note the project_id output
aim project select <project_id>
```

### 3. Register an Agent
```bash
aim agent register "My Agent" --role "assistant"

# Save the credential shown (won't be displayed again)
aim agent login <project_id> <credential>
```

### 4. Add Memories
```bash
aim memory add "First Memory" "This is my first memory content"
aim memory search "first"
```

---

## Data Locations

| Platform | User Data Directory |
|----------|---------------------|
| Windows | `%USERPROFILE%\.aim\` |
| macOS | `~/.aim/` |
| Linux | `~/.aim/` |

**Contents:**
- `registry/registry.db` — Project registry
- `projects/{project_id}/memory.db` — Per-project databases
- `config/settings.toml` — Configuration
- `keys/` — Cryptographic keys
- `backups/` — Automated backups

**Upgrades and uninstalls NEVER delete this directory.**

---

## Optional AI Capabilities

The default installation includes **core memory functionality only** (FTS5 full-text search).

To enable vector embeddings (semantic search):
1. Install Python 3.12+ separately
2. `pip install aim-memory[embeddings]` — installs PyTorch + sentence-transformers (~2 GB)
3. Configure `provider = "sentence_transformers"` in settings

Cloud providers (OpenAI, Ollama) work without local ML frameworks:
```bash
pip install aim-memory[openai]   # or [ollama]
```

---

## Troubleshooting

### Windows
- **Antivirus blocks installer**: Add exception for `AIM-Setup-x64.exe`
- **PATH not updated**: Restart terminal or log out/in
- **DLL errors**: Ensure Visual C++ Redistributable is installed (included in installer)

### macOS
- **"App is damaged"**: `xattr -cr /Applications/AIM.app` then try again
- **Gatekeeper**: System Settings → Privacy & Security → Allow AIM

### Linux
- **AppImage won't run**: `sudo apt-get install libfuse2`
- **GLIBC version error**: Requires glibc 2.35+ (Ubuntu 22.04+)
- **DEB dependency errors**: `sudo apt-get install -f`

---

## Support

- **Issues**: [GitHub Issues](https://github.com/Smit-Kamatnurkar/AIM---AI-Intelligent-Memory/issues)
- **Documentation**: [GitHub Wiki](https://github.com/Smit-Kamatnurkar/AIM---AI-Intelligent-Memory/wiki)
- **API Docs**: `http://localhost:8000/docs` (when server running)