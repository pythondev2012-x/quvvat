# Quvvat ilovasini iOS’da ishlatish — to‘liq qo‘llanma (MacBook)

Bu qo‘llanma Quvvat loyihasini **MacBook’da clone qilgandan keyin** iOS (iPhone/iPad) uchun ishlatish uchun. Hamma buyruqlar **macOS terminali** yoki **OpenCode** ichida bajariladi.

---

## 0. Eng muhim haqiqat (avval o‘qing)

**Imzolanmagan `.ipa` ni iPhone’ga to‘g‘ridan-to‘g‘ri “bosib o‘rnatib” bo‘lmaydi.** Apple imzosi shart. Buning uchun 4 yo‘l bor:

| Yo‘l | Narxi | Amal qilishi | Qayerda |
|---|---|---|---|
| **GitHub Actions’dan unsigned IPA + Sideloadly/AltStore** | Bepul | **7 kun**, keyin qayta imzolash | Mac yoki Windows |
| **Xcode + bepul Apple ID (Personal Team)** | Bepul | **7 kun**, keyin qayta install | Faqat Mac |
| **TestFlight** | **$99/yil** (Apple Developer) | ~90 kun (test), yangilash oson | Mac + App Store Connect |
| **App Store** | **$99/yil** | Doimiy | Mac + App Store Connect |

Tavsiya: avval **bepul yo‘l** (Actions/IPA + Sideloadly yoki Xcode Personal Team). Keyin mijozlar uchun **TestFlight/App Store**.

---

## 1. MacBook’da kerakli dasturlar

### 1.1 Xcode
App Store’dan Xcode o‘rnating. Keyin terminalda:

```bash
xcode-select -p
sudo xcodebuild -runFirstLaunch
xcodebuild -version
```

`xcode-select -p` javobi masalan `/Applications/Xcode.app/Contents/Developer` bo‘lishi kerak.

### 1.2 Flutter
```bash
brew install --cask flutter
# yoki rasmiy saytdan Flutter SDK ni yuklab PATH ga qo'shing

flutter --version
flutter doctor -v
```

`flutter doctor -v` da kamida quyidagilar yashil bo‘lsin:
- Flutter
- Xcode
- Android toolchain (Android uchun ham kerak bo‘lsa)
- Connected device (iPhone ulanganda)

### 1.3 CocoaPods
```bash
brew install cocoapods
# yoki: sudo gem install cocoapods
pod --version
```

### 1.4 iPhone
- iPhone’ni kabel bilan ulang.
- iPhone’da **“Trust this computer?”** → Trust.
- iOS **15.0+** bo‘lishi kerak (loyihada `IPHONEOS_DEPLOYMENT_TARGET = 15.0`).

---

## 2. Loyihani olish va tayyorlash

```bash
git clone https://github.com/pythondev2012-x/quvvat.git
cd quvvat/mobile

flutter pub get
cd ios
pod install --repo-update
cd ..
```

Tekshiruv:

```bash
flutter doctor -v
```

Muhim: API manzili allaqachon production’ga qo‘yilgan:

```dart
// mobile/lib/config/api_config.dart
'https://s1lent.pythonanywhere.com/api'
```

Uni o‘zgartirmang. Sayt va ilova bitta API’dan foydalanadi.

---

## 3. Versiya ma’lumotlari

Hozirgi versiya: **1.4.0+5**. Yangilaganda **3 joy** bir xil bo‘lishi shart:

1. `mobile/pubspec.yaml` → `version: 1.4.0+5`
2. `mobile/lib/config/app_version.dart` → `name = '1.4.0'`, `code = 5`
3. `config/settings.py` → `MOBILE_IOS_VERSION_NAME` / `MOBILE_IOS_VERSION_CODE` (va Android ham)

Server `/api/app-version/` orqali ilovada “Yangilanish mavjud” oynasini chiqaradi. Saytda yangi IPA `downloads/quvvat-ios.ipa` bo‘lishi kerak (gitga kirmaydi — PA’ga qo‘lda yuklanadi).

---

## 4. Build qilish usullari

### 4.1 Eng oson: GitHub Actions’dan unsigned IPA (Mac’da build qilmasdan ham bo‘ladi)

1. GitHub repo → **Actions** → **“Build iOS IPA (unsigned)”**
2. **Run workflow** bosing (yoki `mobile/**` ga push qilganda avtomatik ishga tushadi).
3. Run tugagach **Artifacts** → `quvvat-ios-unsigned` ni yuklab oling.
4. Ichidagi `quvvat-ios-unsigned.ipa` ni oling.

Bu IPA joriy koddan yasalgan (API + barcha tuzatishlar bilan), lekin **imzolanmagan** — 5-bo‘limga o‘ting.

### 4.2 Mac’da bepul Apple ID bilan to‘g‘ridan-to‘g‘ri iPhone’ga o‘rnatish (Xcode)

```bash
cd quvvat/mobile
flutter pub get
cd ios && pod install --repo-update && cd ..
open ios/Runner.xcworkspace
```

Xcode’da:

1. Chapda **Runner** target ni tanlang.
2. **Signing & Capabilities** → **Automatically manage signing** yoqilsin.
3. **Team** → **Personal Team** (Apple ID kiring).
4. **Bundle Identifier**: `uz.quvvat.quvvat` (agar band bo‘lsa, masalan `uz.quvvat.quvvat.macbook` ga o‘zgartiring).
5. iPhone’ni yuqoridagi device ro‘yxatidan tanlang.
6. **▶ Run** bosing.

Birinchii ochilganda iPhone’da:

**Sozlamalar → Umumiy → VPN va qurilma boshqaruvi → Apple ID ga ishonish (Trust)**.

Bu usul **7 kun** ishlaydi, keyin qayta Run qilish kerak.

### 4.3 Mac’da release IPA yasash (unsigned, keyin Sideloadly uchun)

```bash
cd quvvat/mobile
flutter build ios --release --no-codesign

cd build/ios/iphoneos
rm -rf Payload
mkdir -p Payload
cp -R Runner.app Payload/Runner.app
zip -qry quvvat-ios-unsigned.ipa Payload
ls -lh quvvat-ios-unsigned.ipa
```

Natija: `mobile/build/ios/iphoneos/quvvat-ios-unsigned.ipa`.

### 4.4 TestFlight / App Store (pullik, doimiy)

1. Apple Developer Programga qo‘shiling (**$99/yil**) → https://developer.apple.com/programs/
2. App Store Connect’da yangi app yarating, **Bundle ID** `uz.quvvat.quvvat` (yoki o‘zingiznikini ishlating).
3. Xcode’da **Team**ni Developer Team qiling, **Archive** qiling:
   - Product → Archive
   - Distribute App → App Store Connect → Upload
4. TestFlight’ga tester qo‘shing yoki App Store’ga chiqaring.

Muqobil buyruq (signed IPA):

```bash
flutter build ipa --release \
  --export-method app-store \
  --distribution-team-id "YOUR_TEAM_ID"
```

`YOUR_TEAM_ID` — Apple Developer team ID (masalan `ABCDE12345`).

---

## 5. Sideloadly bilan o‘rnatish (bepul, 4.1 yoki 4.3 dagi IPA uchun)

1. https://sideloadly.io → Sideloadly’ni o‘rnating (Mac yoki Windows).
2. iPhone’ni kabel bilan ulang, Trust qiling.
3. `.ipa` ni Sideloadly oynasiga tashlang.
4. Apple ID kiriting (bepul Apple ID bo‘ladi).
5. **Start** bosing.
6. iPhone’da **Sozlamalar → Umumiy → VPN va qurilma boshqaruvi** → sizning Apple ID/developer’ga **Trust**.
7. Ilova ishga tushadi.

⚠️ Bepul imzo **7 kun**. Keyin yana Sideloadly bilan qayta o‘rnating (ma’lumotlar odatda saqlanadi).

---

## 6. Sayt tomoni (yangilanish linki ishlashi uchun)

`GET /api/app-version/` javobida `ios` bo‘lagi bor:

```json
{
  "ios": {
    "version_name": "1.4.0",
    "version_code": 5,
    "url": "https://s1lent.pythonanywhere.com/download/ios/",
    "required": false
  }
}
```

PythonAnywhere’da fayl bo‘lishi kerak:

```text
/home/S1lent/quvvat/downloads/quvvat-ios.ipa
```

Fayl gitda saqlanmaydi (disk kvota uchun `.gitignore` da). Yangi IPA chiqqanda uni **PA Files** orqali qo‘lda yuklang. Shundan keyin ilova ochilganda yangilanish haqida xabar chiqadi va “Yangilash” tugmasi shu havolaga olib boradi.

---

## 7. Ko‘p uchraydigan xatolar

| Xato | Yechim |
|---|---|
| `Signing for "Runner" requires a development team` | Xcode → Runner → Signing & Capabilities → Team tanlang |
| `No profiles for 'uz.quvvat.quvvat' were found` | Bundle ID ni o‘zgartiring yoki Automatic signing yoqilsin |
| `CocoaPods could not find compatible versions` | `cd ios && pod repo update && pod install --repo-update` |
| `flutter doctor` da Xcode yo‘q | `sudo xcode-select -s /Applications/Xcode.app/Contents/Developer` va `sudo xcodebuild -runFirstLaunch` |
| Ilova o‘rnatildi, ochilmayapti | iPhone: Sozlamalar → Umumiy → VPN & Device Management → Trust |
| Kod kelmayapti (Telegram) | PA’da bot ishlab turishi shart: `python manage.py run_telegram_bot` yoki Always-on task |
| `https://s1lent.pythonanywhere.com` ga ulanmayapti | Internet/ATS: `Info.plist` da `NSAllowsArbitraryLoads = true` bor; API manzilini o‘zgartirmang |

---

## 8. OpenCode uchun tayyor promt (MacBook’da clone qilingan repo ichida ochib, shu matnni yozing)

```text
Men MacBook da Quvvat loyihasini clone qildim. Maqsad: ilovani iPhone’da ishlatish uchun iOS build qilish va kerakli fayllarni tayyorlash. Avval repo ichidagi docs/IOS_SETUP_GUIDE.md ni to'liq o'qi.

Vazifalar:
1) `flutter doctor -v`, `xcodebuild -version`, `pod --version` ni tekshir. Agar Xcode/CocoaPods/Flutter yetishmasa, menga aniq o'rnatish buyruqlarini yoz (katta dasturlarni menga so'ramasdan o'rnatma).
2) `cd mobile && flutter pub get` va `cd ios && pod install --repo-update` ni bajar.
3) `mobile/lib/config/api_config.dart` dagi API manzilining `https://s1lent.pythonanywhere.com/api` ekanligini tekshir, o'zgartirma.
4) Versiyani tekshir: pubspec.yaml, mobile/lib/config/app_version.dart, config/settings.py dagi MOBILE_IOS_VERSION_NAME/CODE bir xil bo'lishi kerak. Agar farq bo'lsa, menga xabar ber, o'zgartirishdan oldin so'ra.
5) Imzolanmagan release IPA yasashga harakat qil:
   `flutter build ios --release --no-codesign`
   keyin `build/ios/iphoneos` ichida `Payload/Runner.app` dan `quvvat-ios-unsigned.ipa` (zip) yasa va natijani ko'rsat.
   Agar xato chiqsa, logni o'qi, sababini tushuntir va docs/IOS_SETUP_GUIDE.md dagi "Ko'p uchraydigan xatolar" bo'yicha tuzat.
6) Men Apple Developer ($99/yil) yoki bepul Apple ID foydalanishni xohlayman deb aytmagunimcha, signed IPA / TestFlight / App Store ga o'tma. Faqat unsigned IPA tayyorla.
7) Sideloadly orqali qanday o'rnatishni qisqa qilib yozib ber (7 kunlik imzo haqida eslat).
8) Hech qanday .env, token, parol yoki maxfiy faylni commit qilma. Mening oldingi uncommitted o'zgarishlarimga tegma (main/views.py, main/tasks.py, main/telegram.py, templates/front/about.html, templates/front/all-products.html, test_telegram.py va mobile/android/build/). Faqat iOS build bilan bog'liq o'zgartirishlarni alohida commit qilib, origin/main ga push qil.
9) Oxirida menga aniq natija yoz: IPA yo'li, hajmi, versiya (1.4.0+5), keyingi qadam (Sideloadly yoki TestFlight), va agar PA ga yangi IPA yuklash kerak bo'lsa, to'g'ri joy: /home/S1lent/quvvat/downloads/quvvat-ios.ipa.
```

---

## 9. Qisqa xulosa

- **Mac’da clone qildim** → `flutter pub get`, `pod install`, `flutter doctor`.
- **Bepul**: Xcode Personal Team bilan Run qiling yoki Actions’dan IPA olib Sideloadly bilan o‘rnating (7 kun).
- **Doimiy/mijoz uchun**: Apple Developer $99/yil + TestFlight/App Store.
- **API o‘zgarmaydi**: `https://s1lent.pythonanywhere.com/api`.
- **Yangilanish**: versiyani 3 joyda yangilang, IPA’ni qayta yasang, PA’ga yuklang, `git pull` + Reload.
