# WebRTC
دلایل اصلی نمایش IP اصلی با وجود VPN
# 1. Create and activate virtual environment
python3 -m venv tor_env
source tor_env/bin/activate

# 2. Install required Python packages
pip install stem pysocks requests

# 3. Install Tor (if not installed)
sudo apt update
sudo apt install tor

# 4. Configure Tor
sudo nano /etc/tor/torrc
# Add these lines:
# ControlPort 9051
# CookieAuthentication 1

# 5. Restart Tor
sudo systemctl restart tor

# 6. Run the program
python Ipcode.pyy
