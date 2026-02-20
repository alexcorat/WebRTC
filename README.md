# WebRTC
دلایل اصلی نمایش IP اصلی با وجود VPN
# 1. ابتدا مطمئن شو در محیط مجازی هستی (باید (tor_venv) ابتدای خط فرمان باشد)
# اگر نیستی، فعالش کن:
source tor_venv/bin/activate

# 2. لیست کتابخانه‌های نصب شده را ببین
pip list

# 3. اگر stem در لیست نبود، آن را نصب کن
pip install stem

# 4. بعد از نصب، دوباره لیست را چک کن
pip list | grep stem

# 5. حالا برنامه را اجرا کن
python ip_rotator.py
