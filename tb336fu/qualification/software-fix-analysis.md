# Lenovo Software Fix 7.7.3.15

**VERIFIED для файла. UNKNOWN для сервісної підтримки конкретного планшета.**

[Lenovo DS101291](https://support.lenovo.com/us/en/downloads/ds101291) повернула Access Denied. Користувач завантажив Software_Fix_v7.7.3.15_setup.exe через [Motorola](https://en-us.support.motorola.com/app/answers/detail/a_id/167774). У метаданих Windows ReferrerUrl належить en-us.support.motorola.com, HostUrl належить download.lenovo.com. Ці поля фіксують походження, а довіру до файла перевірено окремо.

- 158 042 664 байти. Версії файла і продукту збігаються. SHA-256 `184793352ac74c653ae15134cf0d837f51a4edb2d1e0200d256db6b30c2bdf93`.
- Windows Authenticode Valid, CN і O Lenovo, Morrisville US. DigiCert Trusted G4 Code Signing RSA4096 SHA384 2021 CA1. Сертифікат чинний 12.05.2026–30.06.2027 UTC.
- RFC 3161 від 16.12.2026 08:08:38 UTC потрапляє в цей інтервал. Перевірено підпис вкладеного CMS і збіг сертифіката TSA з Windows. [Відбитки й обидва видавці](logs/installer.txt).

[Статичний огляд](logs/setup.txt) через 7-Zip 23.01 виявив NSIS, плагін LMSA flash, Android і CDC INF MediaTek. У розпакованому потоці є всі три USB VID/PID з usb_settings.xml, BootROM і SPFlashTool. Пошук без урахування регістру в ASCII та UTF-16LE не знайшов TB336FU, sycamore_row_wifi, ZAFR0462UA, MT6835, DA_BR.bin або da.auth. Пошук охоплює доступний потік, не перевіряє серверний каталог і вкладені формати. 7-Zip позначає BadCmd=13, сума розмірів у списку й потік відрізняються на 2504 байти. Точну повноту розпакування не встановлено.

[HT102605 для сімейства TB336FU](https://pcsupport.lenovo.com/us/en/products/tablets/m-series-tablets/lenovo-idea-tab-lenovo-tab-k11-gen-2-tb336fu-tb336zu-tb336za/zafm/zafm0708in/solutions/ht102605-how-to-use-rescue-and-smart-assistant-lenovo-moto-smart-assistant-smart-device-with-android-system) описує підбір через USB debugging для планшетів, SN, ручний вибір і power-off. Приклад сторінки належить іншому MTM ZAFM0708IN. Fastboot у загальній інструкції стосується телефонів. Вимкнений справний планшет може мати робочий LK. Сценарій одночасної відмови Android, recovery й LK не підтверджений.

Для закриття питання потрібна відповідь Lenovo для ZAFR0462UA ROW .321 про доступну підписану версію, вимоги до облікового запису, підтримку без LK, перелік записів і втрату даних. Не передавати ідентифікатори публічно. Встановлення, старт, розпізнавання через клієнт і Rescue не виконувалися.
