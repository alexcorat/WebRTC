#!/bin/bash
# Quick installation script for IP Changer GUI

echo "===================================="
echo "IP Changer GUI - Installation Script"
echo "===================================="

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Please run as root (use sudo)"
    exit 1
fi

echo "📦 Updating system..."
apt update

echo "📦 Installing Tor..."
apt install -y tor

echo "📦 Installing Python packages..."
pip3 install stem requests

echo "🔧 Configuring Tor..."
cat >> /etc/tor/torrc << EOF

# IP Changer Configuration
ControlPort 9051
CookieAuthentication 1
DNSPort 5353
AutomapHostsOnResolve 1
EOF

echo "🔄 Restarting Tor..."
systemctl restart tor

echo "🔒 Setting DNS protection..."
cat > /etc/resolv.conf << EOF
# DNS Leak Protection
nameserver 1.1.1.1
nameserver 1.0.0.1
EOF

echo "✅ Installation complete!"
echo ""
echo "To run the program:"
echo "  python3 ip_changer_gui_final.py"
echo ""
