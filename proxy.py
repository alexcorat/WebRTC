import requests
import socket
import socks

def test_ip_with_proxy(proxy_type='socks5', proxy_host='127.0.0.1', proxy_port=9050):
    """
    تست IP با استفاده از پروکسی
    """
    # تنظیم پروکسی
    if proxy_type == 'socks5':
        socks.set_default_proxy(socks.SOCKS5, proxy_host, proxy_port)
        socket.socket = socks.socksocket
    
    try:
        # دریافت IP
        ip_response = requests.get('https://api.ipify.org', timeout=10)
        location_response = requests.get(f'https://ipapi.co/{ip_response.text}/json/', timeout=10)
        
        print(f"🌐 IP شما: {ip_response.text}")
        print(f"📍 موقعیت: {location_response.json().get('city', 'نامشخص')}, "
              f"{location_response.json().get('country_name', 'نامشخص')}")
        
    except Exception as e:
        print(f"❌ خطا: {e}")

# تست
test_ip_with_proxy()
