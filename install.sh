#!/bin/bash
# FortiVPN Launcher Installation Script

set -e

echo "========================================="
echo "FortiVPN Launcher Installation"
echo "========================================="
echo

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "Error: Do not run this script as root. Run as your normal user."
    echo "The script will prompt for sudo when needed."
    exit 1
fi

# Get current username
USERNAME=$(whoami)
HOME_DIR=$(eval echo ~$USERNAME)

echo "Installing for user: $USERNAME"
echo "Home directory: $HOME_DIR"
echo

# Step 1: Check prerequisites
echo "[1/6] Checking prerequisites..."
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found. Please install Python 3 first."
    exit 1
fi

if ! command -v openfortivpn &> /dev/null; then
    echo "Error: openfortivpn not found."
    echo "Please install it first:"
    echo "  Fedora/RHEL: sudo dnf install openfortivpn"
    echo "  Debian/Ubuntu: sudo apt install openfortivpn"
    echo "  Arch: sudo pacman -S openfortivpn"
    exit 1
fi

echo "✓ Prerequisites check passed"
echo

# Step 2: Create application directory
echo "[2/6] Creating application directory..."
mkdir -p "$HOME_DIR/Applications/vpn-launcher"
cp vpn_launcher.py "$HOME_DIR/Applications/vpn-launcher/"
chmod +x "$HOME_DIR/Applications/vpn-launcher/vpn_launcher.py"
cp README.md "$HOME_DIR/Applications/vpn-launcher/" 2>/dev/null || true
echo "✓ Application files installed to $HOME_DIR/Applications/vpn-launcher/"
echo

# Step 3: Install helper script
echo "[3/6] Installing helper script (requires sudo)..."
sudo cp vpn-config-helper.sh /usr/local/bin/vpn-config-helper
sudo chmod +x /usr/local/bin/vpn-config-helper
echo "✓ Helper script installed to /usr/local/bin/vpn-config-helper"
echo

# Step 4: Configure passwordless sudo
echo "[4/6] Configuring passwordless sudo for openfortivpn (requires sudo)..."

# Create temporary sudoers file with current username
TEMP_SUDOERS=$(mktemp)
cat > "$TEMP_SUDOERS" << EOF
# Allow user to run openfortivpn and pkill openfortivpn without password
$USERNAME ALL=(ALL) NOPASSWD: /usr/bin/openfortivpn
$USERNAME ALL=(ALL) NOPASSWD: /usr/bin/pkill -TERM openfortivpn
$USERNAME ALL=(ALL) NOPASSWD: /usr/bin/pkill -KILL openfortivpn
EOF

# Validate sudoers file
if sudo visudo -cf "$TEMP_SUDOERS"; then
    sudo cp "$TEMP_SUDOERS" /etc/sudoers.d/openfortivpn
    sudo chmod 440 /etc/sudoers.d/openfortivpn
    echo "✓ Sudoers configuration installed to /etc/sudoers.d/openfortivpn"
else
    echo "Error: Sudoers file validation failed"
    rm "$TEMP_SUDOERS"
    exit 1
fi

rm "$TEMP_SUDOERS"
echo

# Step 5: Install desktop entry
echo "[5/6] Installing desktop entry..."
mkdir -p "$HOME_DIR/.local/share/applications"

# Create desktop entry with current user's home directory
cat > "$HOME_DIR/.local/share/applications/vpn-launcher.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=FortiVPN Launcher
Comment=GUI launcher for OpenFortiVPN connections
Exec=/usr/bin/python3 $HOME_DIR/Applications/vpn-launcher/vpn_launcher.py
Icon=network-vpn
Terminal=false
Categories=Network;
StartupNotify=true
StartupWMClass=Vpn-launcher
Keywords=vpn;fortinet;network;
EOF

# Update desktop database
if command -v update-desktop-database &> /dev/null; then
    update-desktop-database "$HOME_DIR/.local/share/applications/" 2>/dev/null || true
fi

echo "✓ Desktop entry installed"
echo

# Step 6: Summary
echo "[6/6] Installation complete!"
echo
echo "========================================="
echo "Installation Summary"
echo "========================================="
echo "Application: $HOME_DIR/Applications/vpn-launcher/"
echo "Helper script: /usr/local/bin/vpn-config-helper"
echo "Sudoers config: /etc/sudoers.d/openfortivpn"
echo "Desktop entry: $HOME_DIR/.local/share/applications/vpn-launcher.desktop"
echo
echo "Next steps:"
echo "1. Launch 'FortiVPN Launcher' from your application menu"
echo "2. Configure your VPN settings in the Settings panel"
echo "3. Connect to your VPN"
echo
echo "You can also run the application from terminal:"
echo "  $HOME_DIR/Applications/vpn-launcher/vpn_launcher.py"
echo
