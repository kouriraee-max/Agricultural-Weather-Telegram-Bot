# هواشناسی کشاورزی آذربایجان غربی 

بک ربات تلگرامی با زبان پایتون که این امکان رو میده تمام شهر های آذربایجان غربی و برخی شهر های آذربایجان شرغی را به صورت خودکار همراه با جزئیات به گروه وصل شده ارسال میکند.

#۱ اطلاعات دریافتی:

اطلاعات هواشناسی هر شهر را دریافت و با ریز جزئیات هایی مثل سرعت باد / درصد بارندگی / درجه هوا و....
همراه با اطلاهاتی مربوط به باغداری را روزی ۱ بار پخش میکند.

#۲:روش کار:

## 1. ساخت ربات تلگرام

1. وارد ربات [@BotFather](https://t.me/BotFather) شوید.
2. دستور `/newbot` را ارسال کنید.
3. نام و شناسه دلخواه ربات را انتخاب کنید.
4. توکن API دریافتی را کپی و در مکانی امن ذخیره کنید.

## 2. اضافه کردن ربات به گروه

1. ربات را به گروه تلگرامی موردنظر اضافه کنید.
2. دسترسی ارسال پیام را برای ربات فعال کنید.
3. در صورت استفاده از گروه‌های موضوع‌بندی‌شده (Topics)، مطمئن شوید ربات اجازه ارسال پیام در تاپیک موردنظر را دارد.

## 3. تنظیم اطلاعات در GitHub

وارد مخزن پروژه شوید و مسیر زیر را دنبال کنید:

`Settings → Secrets and variables → Actions`

روی `New repository secret` کلیک کنید و متغیرهای زیر را بسازید:

| نام Secret  | مقدار                                                  |
| ----------- | ------------------------------------------------------ |
| `BOT_TOKEN` | توکن دریافتی از BotFather                              |
| `CHAT_IDS`  | شناسه گروه و تاپیک مقصد، مطابق قالب پشتیبانی‌شده در کد |

نکته امنیتی: توکن ربات را در فایل‌های عمومی مخزن قرار ندهید.

## 4. نصب وابستگی‌های پروژه

فایل `requirements.txt` باید کتابخانه‌های موردنیاز پروژه را داشته باشد.

نمونه:

```txt
aiohttp>=3.9
jdatetime>=5.0
```

GitHub Actions هنگام اجرای پروژه این وابستگی‌ها را نصب می‌کند.

## 5. فعال‌سازی اجرای خودکار

فایل Workflow در مسیر زیر قرار می‌گیرد:

`.github/workflows/daily.yml`

برای اجرای روزانه و امکان اجرای دستی، تنظیمات زمان‌بندی به این صورت است:

```yaml
on:
  schedule:
    - cron: '30 3 * * *'
  workflow_dispatch:
```

این زمان‌بندی معادل ساعت ۷ صبح به وقت ایران است.

همچنین هنگام اجرای برنامه باید Secretها به متغیرهای محیطی منتقل شوند:

```yaml
env:
  BOT_TOKEN: ${{ secrets.BOT_TOKEN }}
  CHAT_IDS: ${{ secrets.CHAT_IDS }}
```



```yaml
- name: Install dependencies
  run: pip install -r requirements.txt

- name: Run weather bot
  run: python send_report.py
```

## 6. اجرای آزمایشی ربات

1. وارد بخش `Actions` در GitHub شوید.
2. Workflow با نام `Daily agri weather` را انتخاب کنید.
3. روی `Run workflow` کلیک کنید.
4. منتظر پایان اجرای برنامه بمانید.
5. گروه تلگرام را بررسی کنید.

اگر اجرای Workflow موفق باشد و گزارش در گروه ارسال شود، ربات با موفقیت فعال شده است.

ــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــــ

# West Azerbaijan Agricultural Weather

A Telegram bot developed in Python that automatically sends detailed weather information for all cities in West Azerbaijan Province and some cities in East Azerbaijan Province to a connected Telegram group.

# 1. Received Information

The bot collects weather information for each city, including detailed data such as:

- Wind speed
- Probability of precipitation
- Temperature
- And other weather details

It also sends orchard-related information once a day.

# 2. How It Works

## 1. Create a Telegram Bot

1. Open [@BotFather](https://t.me/BotFather).
2. Send the `/newbot` command.
3. Choose a name and username for your bot.
4. Copy the API token and store it securely.

## 2. Add the Bot to Your Group

1. Add the bot to your Telegram group.
2. Enable permission for the bot to send messages.
3. If your group uses Topics, make sure the bot has permission to send messages in the desired topic.

## 3. Configure GitHub Secrets

Open your GitHub repository and navigate to:

`Settings → Secrets and variables → Actions`

Click `New repository secret` and create the following secrets:

| Secret Name | Value |
|---|---|
| `BOT_TOKEN` | Token received from BotFather |
| `CHAT_IDS` | Destination group and topic ID, according to the format supported by the code |

**Security Note:** Do not place your bot token in public repository files.

## 4. Install Project Dependencies

The `requirements.txt` file must contain the required libraries.

Example:

```txt
aiohttp>=3.9
jdatetime>=5.0
```

GitHub Actions installs these dependencies when running the project.

## 5. Enable Automatic Execution

The workflow file is located at:

`.github/workflows/daily.yml`

Use the following configuration for daily automatic execution and manual runs:

```yaml
on:
  schedule:
    - cron: '30 3 * * *'
  workflow_dispatch:
```

This schedule corresponds to 7:00 AM Iran time.

The Secrets must also be passed as environment variables:

```yaml
env:
  BOT_TOKEN: ${{ secrets.BOT_TOKEN }}
  CHAT_IDS: ${{ secrets.CHAT_IDS }}
```

```yaml
- name: Install dependencies
  run: pip install -r requirements.txt

- name: Run weather bot
  run: python send_report.py
```

## 6. Test the Bot

1. Open the `Actions` tab in GitHub.
2. Select the workflow named `Daily agri weather`.
3. Click `Run workflow`.
4. Wait for the workflow to finish.
5. Check your Telegram group.

If the workflow runs successfully and the report is sent to the group, the bot is activated.

## 7. Automatic Operation

After successful setup, the bot operates automatically according to the configured schedule.

#Dveloper:KO_Kouri
## 7. عملکرد خودکار ربات

پس از راه‌اندازی موفق، ربات بدون نیاز به اجرای دستی، طبق زمان‌بندی تعیین‌شده فعالیت می‌کند

