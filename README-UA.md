# PulseLinux-Sycamore · Phase 2B · TB336FU

**Офлайн-збірка та тести пройшли. Фізичний запуск залишається заблокованим.** Не застосовуйте донорські сценарії інсталяції, створення образів або змін завантажувача. У цій фазі не було доступу до планшета, Rescue, змін GPT або запису розділів. Звичайні Linux Image, окремі initramfs і DTB не є Android boot images.

## Де шукати результати

- [Матриця готовності, PMIC, BOE, Himax, GPU, Mesa та microSD](tb336fu/reports/readiness.md)
- [Карта фізичної пам’яті й перевірка меж](tb336fu/reports/memory-map.md)
- [Аудит попередніх комітів та 372 попереджень CONNSYS](tb336fu/reports/audit.md)
- [Контрольний список живлення та температури](tb336fu/reports/power-safety.md)
- [Офіційне відновлення і потрібні підтвердження](tb336fu/reports/recovery.md)
- [Числові дані .321](tb336fu/hardware/stock.json) та [стан карти пам’яті](tb336fu/hardware/memory.json).

Локальна гілка `feature/tb336fu-hardware-enablement` продовжує `feature/tb336fu-bringup` з db4e3cb у `D:\Projects\PulseLinux-Sycamore`. [База донора](https://github.com/jimmielin/xt2575-mainline-linux/tree/c749f3862e39650552e2017acd01fc159eaa6b31) та [ядро MT6835 Linux 7.4](https://github.com/jimmielin/linux/tree/42f8bad04d3e208a652621088b6f6c25a7588664) збережені. Відкривайте репозиторій з WSL Git. Для двох оригінальних символьних посилань systemd Git for Windows може показувати хибні зміни.

## Відтворення

З архіву відновіть історію через `git clone -b feature/tb336fu-hardware-enablement PulseLinux.bundle PulseLinux-Sycamore` або використайте наявний репозиторій. Патчі patches/ призначені для бази db4e3cb. kernel-integration.diff показує зміни дерева ядра, які також вносять скрипти. Не накладайте їх двічі. У radio.bundle збережено вихідну базу CONNSYS до змін 2B. hardware/connsys.patch застосовується в окремому клоні автоматично.

WSL Ubuntu 24.04. Наявний кеш `/var/tmp/pulse-tb336fu-2a` створений root. Для окремого відтворення виберіть новий робочий каталог на Linux ext4 без пробілів. Перший запуск потребує мережі для вихідних кодів, пакунків і sparse. Після підготовки кешу тести працюють без планшета. Повне ядро не входить у ZIP.

```bash
cd /mnt/d/Projects/PulseLinux-Sycamore/tb336fu
export W="$HOME/pulse-build-2b"
bash scripts/setup.sh
JOBS=7 bash scripts/build.sh
```

Для збірки без радіомодулів додайте `RADIO=0`. Вивід у W/run.*. Під час повторення з архіву можна клонувати radio.bundle в порожній W/radio до build.sh. Для перевірки файлів ZIP у корені розпакованого пакета виконайте `sha256sum -c SHA256SUMS`.

## Перевірки

1. Повторна інкрементальна збірка з перекомпіляцією init/main.o у трьох профілях та ключових драйверів development. Нові Image для minimal, development та virt. В ARM64 vmlinux не знайдено невизначених символів. Перевірено залежності семи зовнішніх модулів. DTC, dtbs_check, dt-doc-validate та dt-validate -m пройдено. Першу помилку схеми MMC усунено після підтвердження однакового mux у state_uhs і default.
2. Хостові тести UBSan і Clang Static Analyzer, Clang для двох драйверів із прапорцями Kbuild, sparse з коміту 56b9aef7e92602dceb11a8d9e4f17026405edb79. Пакет Ubuntu і збірка з Git показують однакову версію 0.6.4. Лише перевірена збірка з Git пройшла checker-valid для потрібного синтаксису.
3. QEMU virt без дисків та мережі, KUnit 5/5, діагностичний initramfs BusyBox, інтерактивна shell, proc/sys ro. Окремо 4 групи тестів пам’яті, 3 thermal та 1 формат Himax. Тест температури запускався окремо і доданий до build.sh. Випробування регістрів використовують синтетичні дані. Реальної I²C-транзакції не було.
4. Зовнішні модулі зберігаються окремо від initramfs. Clang CONNSYS 372 → 180. Новий опис Wi-Fi перевірено окремою збіркою. logs/replay.log містить остаточний повний журнал радіомодулів. logs/final.log показує попередній наскрізний запуск. Конфігурації Kconfig, фактичні .config під назвою kernel.config та результати збірки містяться в ZIP.

## Робота з власними даними

Для повторення витягу з власних файлів заводського пакета використовуйте чистий FDT без заголовка Android DT table. Для .321 база та overlay починалися зі зміщення 64 у відповідних таблицях. Перевірте контрольні суми у logs/stock-hashes.txt.

```bash
fdtoverlay -i base -o stock overlay
"$W/env/bin/python" scripts/evidence.py stock > "$W/stock-check.json"
cmp hardware/stock.json "$W/stock-check.json"
python3 tests/memory.py
python3 tests/thermal.py
python3 scripts/himax.py --test
```

Права на поширення himax_boe_fw.bin не підтверджені. У комплекті немає бінарного файла. `python3 scripts/himax.py /path/to/extracted/vendor` перевіряє структуру локального firmware/himax_boe_fw.bin за форматом донора й обчислює SHA-256. За потреби другий аргумент задає наявний приватний каталог поза репозиторієм для копії без перезапису. Це не тест автентичності чи сумісності. Не використовуйте himax_boe_mp.bin як заміну.

Монітор SGM41513D зберігає перетворення за [таблицями SG Micro](https://www.sg-micro.com/rect/assets/58a4fe4d-da1d-49a3-b312-5664211d9016/SGM41513_SGM41513A_SGM41513D.pdf#page=39). REG04 є заданою напругою, не виміром батареї. Без даних збігу драйвер відмовляє до доступу до шини. UPM7610 без підтвердженої карти регістрів не виконує операцій. Немає заряджання, OTG, PD або керування VBUS з цих прототипів.

Збережені ліцензії та авторство донора. Нові тести й код ядра GPL-2.0-only, DTS також BSD-2-Clause. Для BusyBox-static arm64 додано повідомлення в licenses/ та [посилання на джерела Ubuntu](https://launchpad.net/ubuntu/+source/busybox/1:1.36.1-6ubuntu3.1).
