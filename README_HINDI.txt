👑 VIP HOSTING BOT - KAISE CHALAYE (Hindi Guide)
================================================

┌──────────────────────────────────────────┐
│ STEP 1 : SETTINGS.txt kholo               │
│ Is zip me ek file hai SETTINGS.txt        │
│ Usme 6 BOX bane hain, har box me likha    │
│ hai kya dalna hai aur kahan se milega.    │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│ STEP 2 : Ye 3 cheezein zaroor bharo       │
│                                           │
│ BOX 1  BOT_TOKEN=   <- @BotFather se      │
│ BOX 2  ADMIN_IDS=   <- @userinfobot se    │
│                        (ye aapka Chat ID) │
│ BOX 3  OWNER_USERNAME=@aapka_username     │
└──────────────────────────────────────────┘

Example (sahi bhara hua):
    BOT_TOKEN=123456789:ABCdefGHIjkl
    ADMIN_IDS=987654321
    OWNER_USERNAME=@rahul_vip

┌──────────────────────────────────────────┐
│ STEP 3 : Paisa kamana hai to BOX 4 bharo  │
│ UPI_ID=rahul@paytm                        │
│ UPI_NAME=Rahul                            │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│ STEP 4 : Bot chalao                       │
│  pip install -r requirements.txt          │
│  python bot.py                            │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│ STEP 5 : Telegram me apna bot kholo       │
│ /start dabao -> Admin Panel ka button     │
│ dikhega (/admin bhi chalega)              │
└──────────────────────────────────────────┘

⚠️ '=' ke aage peeche space mat lagao, quotes (" ") mat lagao.
⚠️ Token kisi ko mat dikhao.
⚠️ Paisa aaya ya nahi, Approve karne se pehle apne UPI app me check karo.

================================================
📱 MOBILE (TERMUX) ME CHALANE KA ASAN TARIKA
================================================
1. Termux ko F-Droid se install karo (Play Store wala purana hai)
2. Zip ko phone me extract karo (Downloads me)
3. SETTINGS.txt ko text editor se kholo, box bharo, save karo
4. Termux kholo aur ye 3 lines ek-ek karke paste karo:

     termux-setup-storage
     cd ~/storage/downloads/vip_hosting_bot
     bash start.sh

5. "VIP Hosting Bot started" dikhe to Telegram me bot kholo -> /start
6. Band karne ke liye Termux me CTRL + C
