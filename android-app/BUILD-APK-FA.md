# ساخت فایل APK اندروید

این پروژه در اصل یک برنامه React/Vite است و با پوسته Capacitor به اندروید تبدیل می‌شود.

## ساخت APK با GitHub Actions
1. این پوشه را در یک مخزن GitHub بارگذاری کنید.
2. از بخش **Actions** گردش‌کار **Build Android APK** را انتخاب کنید.
3. روی **Run workflow** بزنید و منتظر پایان موفق کار بمانید.
4. در خروجی همان اجرا، بخش **Artifacts**، فایل `iranian-ocr-history-debug-apk` را دانلود کنید. داخل ZIP خروجی، `app-debug.apk` قرار دارد.

## ساخت محلی (نیازمند Android SDK و JDK 17)
```bash
npm install
npm run build
npx cap add android
npx cap sync android
cd android
./gradlew assembleDebug
```

مسیر APK خروجی:
`android/app/build/outputs/apk/debug/app-debug.apk`

## نکته
در محیط فعلی Android SDK/Gradle نصب نیست و نصب وابستگی‌های npm نیز به‌دلیل محدودیت/وقفه شبکه کامل نشد؛ بنابراین APK نهایی در این محیط کامپایل و تست نشده است. فایل APK باید با مراحل بالا ساخته شود. این نسخه پوسته اندرویدی برای برنامه وب بازسازی‌شده است، نه سورس یا اپلیکیشن رسمی Microsoft OneNote.
