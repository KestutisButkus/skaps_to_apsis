### ✅ Optimizuota santrauka – Django + Gunicorn + Nginx serveris (su HTTPS)  

---

#### 1. Serverio paruošimas
```bash
# atnaujinimai
sudo apt update && sudo apt upgrade -y

# bazinės priklausomybės
sudo apt install -y python3 python3-venv python3-pip git nginx certbot python3-certbot-nginx
```

---

#### 2. SSH prieiga
- Sukurtas **SSH raktas** (`ssh-keygen`) ir įkeltas į serverį.  
- Įjungtas prisijungimas su slaptažodžiu (fallback).  

---

#### 3. Projekto gavimas
```bash
# prisijungus į serverį
git clone https://github.com/.../Skaps_django_project.git
cd Skaps_django_project

# virtuali aplinka
python3 -m venv venv
source venv/bin/activate

# priklausomybės
pip install -r requirements.txt
```

---

#### 4. Gunicorn paleidimas (rankiniu būdu testavimui)
```bash
gunicorn --workers 3 --bind 127.0.0.1:8000 skaps_project.wsgi:application
```

---

#### 5. Gunicorn kaip paslauga (systemd)
Failas: `/etc/systemd/system/gunicorn.service`
```ini
[Unit]
Description=Gunicorn for Skaps Django project
After=network.target

[Service]
User=as
Group=www-data
WorkingDirectory=/home/as/Skaps_django_project
ExecStart=/home/as/Skaps_django_project/venv/bin/gunicorn --workers 3 --bind 127.0.0.1:8000 skaps_project.wsgi:application

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable gunicorn
sudo systemctl start gunicorn
```

Patikrinimas:
```bash
systemctl status gunicorn
ps aux | grep gunicorn
```

---

#### 6. Nginx konfigūracija
Failas: `/etc/nginx/sites-available/skaps_project`
```nginx
server {
    listen 80;
    server_name skaps.duckdns.org;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/skaps_project /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

#### 7. SSL sertifikatas (Let's Encrypt + DuckDNS)
```bash
sudo certbot --nginx -d skaps.duckdns.org
```
Rezultatas:  
- Certifikatas `/etc/letsencrypt/live/skaps.duckdns.org/fullchain.pem`  
- Auto atnaujinimas su `certbot renew` (cron/systemd jau pridėtas).  

---

#### 8. Veikiantis puslapis
- Pasiekiamas per `https://skaps.duckdns.org`  
- Palaiko PWA („install app“) nes yra HTTPS.  

---

#### 9. Stebėjimas realiu laiku
**Nginx prisijungimų srautas:**
```bash
sudo tail -f /var/log/nginx/access.log
```

**Gunicorn prisijungimai (tik paleidus be log failų):**
```bash
journalctl -u gunicorn -f
```

---

🔑 Esmė:  
- Apache **pašalintas** (kad netrukdytų 80 porte).  
- Naudojamas **DuckDNS domenas + Let’s Encrypt** (nebe tik IP).  
- Gunicorn tvarkingai paleidžiamas kaip **systemd service**.  
- Nginx tvarko tiek HTTP → HTTPS, tiek proxy į Gunicorn.  