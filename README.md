# FortiVPN GUI Launcher

A Python/Tkinter GUI application for managing OpenFortiVPN connections with secure password storage via GNOME Keyring.

## Features

- 🔐 Secure password storage using GNOME Keyring
- 📝 GUI-based configuration editor with admin authentication
- 🔄 Real-time connection status and logs
- ⚙️ Config management (gateway, port, username, trusted cert)
- 🖥️ Native GNOME integration with pkexec for admin operations
- 🚀 Passwordless VPN connection/disconnection via sudo

## Prerequisites

### For Fedora/RHEL-based distros:
```bash
sudo dnf install python3-tkinter python3-keyring libsecret openfortivpn polkit git
```

### For Debian/Ubuntu-based distros:
```bash
sudo apt install python3-tk python3-keyring gnome-keyring openfortivpn policykit-1 git
```

### For Arch-based distros:
```bash
sudo pacman -S tk python-keyring libsecret openfortivpn polkit git
```

## Installation

### Automated Installation

1. Clone this repository:
```bash
git clone https://github.com/YOUR_USERNAME/vpn-launcher.git
cd vpn-launcher
```

2. Run the installation script:
```bash
./install.sh
```

The install script will:
- Create `~/Applications/vpn-launcher/` directory
- Copy application files
- Install helper script to `/usr/local/bin/`
- Configure passwordless sudo for openfortivpn
- Install desktop entry
- Set proper permissions

### Manual Installation

If you prefer to install manually:

1. **Create application directory:**
```bash
mkdir -p ~/Applications/vpn-launcher
cp vpn_launcher.py ~/Applications/vpn-launcher/
chmod +x ~/Applications/vpn-launcher/vpn_launcher.py
```

2. **Install helper script:**
```bash
sudo cp vpn-config-helper.sh /usr/local/bin/vpn-config-helper
sudo chmod +x /usr/local/bin/vpn-config-helper
```

3. **Configure passwordless sudo:**
```bash
# Validate sudoers file first
sudo visudo -cf openfortivpn-sudoers

# If validation passes, install it
sudo cp openfortivpn-sudoers /etc/sudoers.d/openfortivpn
sudo chmod 440 /etc/sudoers.d/openfortivpn
```

**Note:** Edit `openfortivpn-sudoers` and replace `anthony` with your username before installing.

4. **Install desktop entry:**
```bash
mkdir -p ~/.local/share/applications
cp vpn-launcher.desktop ~/.local/share/applications/

# Update the Exec path in the desktop file to match your home directory
sed -i "s|/home/anthony|$HOME|g" ~/.local/share/applications/vpn-launcher.desktop

update-desktop-database ~/.local/share/applications/
```

## Usage

### First-Time Setup

1. Launch "FortiVPN Launcher" from your application menu or run:
   ```bash
   ~/Applications/vpn-launcher/vpn_launcher.py
   ```

2. If no configuration exists, you'll be prompted for admin authentication and taken to the Settings panel

3. Fill in your connection settings:
   - **Gateway**: Your VPN gateway address
   - **Port**: Usually 443
   - **Username**: Your VPN username
   - **Trusted Cert**: Certificate fingerprint (SHA256 digest from error message if needed)

4. Click "Save Config"

5. **Important**: The GUI only configures basic settings. For proper DNS and routing, you need to manually add additional options to `/etc/openfortivpn/config`. See `config.sample` for all available options, especially:
   ```
   set-routes = 1
   set-dns = 1
   pppd-use-peerdns = 1
   ```
   These settings ensure internal DNS resolution and routing work correctly.

6. To save your VPN password:
   - Enter current password (leave blank if not set)
   - Enter new password
   - Confirm new password
   - Click "Save Password"

6. Click "Back" to return to main screen

### Connecting to VPN

1. Username will auto-populate from config
2. Password will auto-populate from keyring if saved
3. Click "Connect"
4. Monitor connection in the log window

### Disconnecting

Click "Disconnect" to terminate the VPN connection.

### Editing Configuration

1. Click "Settings…"
2. Authenticate with your system password
3. Edit configuration as needed
4. Click "Save Config" to apply changes

## Security Notes

- **Password Storage**: VPN passwords are stored in GNOME Keyring with encryption
- **Admin Operations**: Settings panel requires pkexec authentication
- **VPN Connection**: Uses passwordless sudo (configured via sudoers) - no authentication required
- **Config File**: `/etc/openfortivpn/config` is protected and only accessible via helper script

## Architecture

```
~/Applications/vpn-launcher/
├── vpn_launcher.py          # Main GUI application
├── vpn-config-helper.sh     # Helper for config read/write
├── openfortivpn-sudoers     # Sudoers configuration template
├── config.sample            # Sample OpenFortiVPN config with all options
└── README.md

System files:
├── /usr/local/bin/vpn-config-helper
├── /etc/sudoers.d/openfortivpn
├── /etc/openfortivpn/config
└── ~/.local/share/applications/vpn-launcher.desktop
```

## Troubleshooting

### "No module named keyring"
Install python3-keyring package for your distro.

### Certificate Validation Errors
1. Copy the SHA256 digest from the error in the connection log
2. Open Settings → paste into "Trusted Cert" field
3. Save Config

### "sudo: a password is required"
The sudoers file isn't installed correctly. Reinstall with:
```bash
sudo visudo -cf openfortivpn-sudoers
sudo cp openfortivpn-sudoers /etc/sudoers.d/openfortivpn
sudo chmod 440 /etc/sudoers.d/openfortivpn
```

### Disconnect doesn't work
Ensure pkill is allowed in sudoers and run:
```bash
sudo pkill -KILL openfortivpn
```

## Uninstallation

```bash
# Remove application files
rm -rf ~/Applications/vpn-launcher

# Remove desktop entry
rm ~/.local/share/applications/vpn-launcher.desktop
update-desktop-database ~/.local/share/applications/

# Remove system files (requires sudo)
sudo rm /usr/local/bin/vpn-config-helper
sudo rm /etc/sudoers.d/openfortivpn
```

## License

MIT License - Free for personal and commercial use.

## Contributing

Feel free to submit issues and pull requests on GitHub.
