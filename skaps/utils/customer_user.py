import re
import unicodedata
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.contrib.auth.models import User, Group


def _ascii_prefix(name: str) -> str:
    normalized = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-z0-9]", "", normalized.lower())
    return (cleaned[:3] or "kl").ljust(2, "x")


def create_customer_user(customer, request):
    # 1. Patikrinam, ar klientas turi el. paštą
    if not customer.customer_email:
        return None

    # 2. Jei vartotojas jau yra — nedubliuojam
    if customer.user:
        return customer.user

    # 3. Sukuriam vartotojo vardą
    base_username = _ascii_prefix(customer.customer_name)

    counter = 1
    while True:
        if counter > 9999:
            raise ValueError("Pasiekta maksimalus vartotojo numeris 9999")

        username_candidate = f"{base_username}{counter:02d}".strip().lower()
        if not User.objects.filter(username=username_candidate).exists():
            username = username_candidate
            break
        counter += 1

    # 4. Sukuriam vartotoją
    user = User.objects.create_user(
        username=username,
        email=customer.customer_email,
        password=username,
        first_name=customer.customer_name
    )

    # 5. Priskiriam prie grupės "group_user"
    group, _ = Group.objects.get_or_create(name="group_user")
    user.groups.add(group)

    # 6. Susiejam su klientu
    customer.user = user
    customer.must_change_password = True
    customer.save()

    # 7. Išsiunčiam HTML laišką
    login_url = request.build_absolute_uri("/login/")

    subject = "Jūsų prisijungimo duomenys"

    text_body = (
        f"Sveiki, {customer.customer_name},\n\n"
        f"Jūsų paskyra sukurta.\n"
        f"Prisijungimo vardas: {username}\n"
        f"Laikinas slaptažodis: {username}\n"
        f"Prisijungę galėsite jį pasikeisti.\n\n"
        f"Prisijungimo nuoroda: {login_url}"
    )

    html_body = f"""
    <!DOCTYPE html>
    <html lang="lt">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin:0; padding:0; background: linear-gradient(135deg, #eef2ff 0%, #fde8f5 100%); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;">
    <div style="max-width: 520px; margin: 40px auto; padding-bottom: 40px; background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 2px 16px rgba(0,0,0,0.07);">
    
        <div style="background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%); padding: 36px 32px; text-align: center;">
            <div style="width: 56px; height: 56px; background: rgba(255,255,255,0.2); border-radius: 50%; margin: 0 auto 14px; line-height: 56px; font-size: 24px; color: #fff;">
                ✓
            </div>
            <p style="margin: 0; color: #ffffff; font-size: 22px; font-weight: 700;">Paskyra sukurta!</p>
            <p style="margin: 6px 0 0; color: rgba(255,255,255,0.75); font-size: 14px;">Viskas paruošta — galite pradėti</p>
        </div>
    
        <div style="padding: 32px;">
            <p style="margin: 0 0 18px; color: #333; font-size: 15px;">Sveiki, <strong>{customer.customer_name}</strong></p>
            <p style="margin: 0 0 22px; color: #555; font-size: 14px; line-height: 1.7;">Jūsų paskyra sėkmingai sukurta.
                Žemiau rasite prisijungimo duomenis:</p>
    
            <div style="border: 1.5px solid #e0e0f8; border-radius: 10px; padding: 18px 20px; margin-bottom: 24px; background: #fafafe;">
                <table style="width: 100%; border-collapse: collapse;">
                    <tr style="border-bottom: 1px solid #eeeef8;">
                        <td style="font-size: 13px; color: #888; padding: 0 0 12px;">Prisijungimo vardas</td>
                        <td style="font-size: 14px; font-weight: 600; color: #333; font-family: 'Courier New', monospace; text-align: right; padding: 0 0 12px;">
                            {username}
                        </td>
                    </tr>
                    <tr>
                        <td style="font-size: 13px; color: #888; padding: 12px 0 0;">Laikinas slaptažodis</td>
                        <td style="font-size: 14px; font-weight: 600; color: #333; font-family: 'Courier New', monospace; text-align: right; padding: 12px 0 0;">
                            {username}
                        </td>
                    </tr>
                </table>
            </div>
    
            <a href="{login_url}"
               style="display: block; text-align: center; background: linear-gradient(135deg, #6366f1, #a855f7); color: #ffffff; padding: 14px; border-radius: 10px; text-decoration: none; font-size: 15px; font-weight: 600;">Prisijungti
                dabar →</a>
    
            <p style="margin: 20px 0 0; font-size: 12px; color: #aaa; text-align: center;">Slaptažodį rekomenduojame
                pasikeisti iš karto po pirmojo prisijungimo.</p>
        </div>
    
        <div style="padding: 16px 32px; border-top: 1px solid #f0f0f8; text-align: center;">
            <p style="margin: 0; font-size: 11px; color: #ccc;">Šis laiškas išsiųstas automatiškai — neatsakykite į jį.</p>
        </div>
        
    </div>
    <div style="height: 24px;"></div>
    </body>
    </html>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_body,  # tekstinis variantas (fallback)
        from_email=f"SkAps NoReply <{settings.DEFAULT_FROM_EMAIL}>",
        to=[customer.customer_email],
        headers={"Reply-To": "noreply@nowhere.com"},
    )
    email.attach_alternative(html_body, "text/html")  # HTML variantas
    email.send(fail_silently=False)

    return user
