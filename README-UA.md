# PulseLinux-Sycamore · Phase 2C

**STOP для фізичного старту.** Офлайн-порт Lenovo Idea Tab TB336FU, MT6835. Android опитано тільки на читання через авторизований ADB. Без перезавантаження, розблокування, Rescue, запису розділів, зміни LK або створення Android boot images. Не застосовувати засоби встановлення донора до TB336FU.

- [Готовність компонентів, BOE, Himax, PMIC та GPU](tb336fu/reports/phase2c.md)
- [Фізичні межі Android і невідомі адреси](tb336fu/reports/runtime-memory.md)
- [Контрольний список завантаження та відновлення](tb336fu/reports/boot-readiness.md)
- [Граф живлення Graphviz](tb336fu/reports/power.dot) і [первинні числові дані](tb336fu/hardware/stock.json)
- [CONNSYS 372 → 180 → 132](tb336fu/reports/connsys-2c.md)
- [Майбутні тести графіки](tb336fu/graphics/future.md) і [безпека живлення](tb336fu/reports/power-safety.md)

Інші звіти 2B залишено як історичні матеріали. Поточний стан відображено у звітах вище. Гілка feature/tb336fu-boot-readiness продовжує a92e9c7. Збережено [історію донора](https://github.com/jimmielin/xt2575-mainline-linux/tree/c749f3862e39650552e2017acd01fc159eaa6b31), окремо зафіксовано [дерево ядра](https://github.com/jimmielin/linux/tree/42f8bad04d3e208a652621088b6f6c25a7588664). Це модифіковане дерево Linux 7.4.

## Результати

Інкрементальна перебудова трьох ARM64 Image з перекомпіляцією init/main, BOE і Himax. DTC, dtbs_check, перевірка bindings та DTB, UBSan, Clang Static Analyzer, sparse для обох модулів, KUnit 6/6 у QEMU, BusyBox initramfs, перевірка імпортів семи модулів. Сім тестів пам’яті, два графа живлення, чотири thermal, два панелі та два формату firmware. Остаточні перевірки зон і GPU повторено окремо після наскрізної збірки. В ARM64 userspace пройдено EGL/GLES pixel readback через softpipe і тест Weston headless. Фізичне прискорення не доведено.

## Відтворення у WSL Ubuntu 24.04

Для відновлення із ZIP можна виконати `git clone -b feature/tb336fu-boot-readiness PulseLinux.bundle PulseLinux-Sycamore`. Для наявного репозиторію перейти до каталогу tb336fu. Використовувати Git у WSL, оскільки Git for Windows може інакше трактувати два upstream symlink у rootfs-overlay.

```bash
cd /mnt/d/Projects/PulseLinux-Sycamore/tb336fu
export W="$HOME/pulse-2c-build"
bash scripts/setup.sh
bash graphics/prepare.sh
GRAPHICS=1 JOBS=7 bash scripts/build.sh
```

Вибирайте новий каталог ext4 без пробілів. На цьому ПК поточні результати в /var/tmp/pulse-tb336fu-2a у WSL, власник root. Для першої підготовки потрібна мережа. Графічний профіль отримує підписані індекси Ubuntu Noble, завантажує пакети ARM64 у відокремлений кеш та розпаковує їх без інсталяції у Windows. Це тестова збірка, не образ ОС. Для звичайного запуску без графіки пропустити graphics/prepare.sh та GRAPHICS=1. RADIO=0 пропускає радіомодулі. Логи у W/run.*. В архіві є маніфест пакетів, вихідні зміни, модулі та Image. Самі пакети Mesa завантажуються скриптом.

scripts/zones.py — окремий необов’язковий збирач тільки для читання. Не входить до build.sh. Потребує adb у PATH та єдиного авторизованого TB336FU. Інші офлайн-тести використовують збережені hardware/zones.json і runtime.json без серійного номера.

```bash
python3 tests/memory.py
python3 tests/power_graph.py
python3 tests/thermal.py
python3 -B tests/panel.py
python3 scripts/himax.py --test
python3 tests/board.py
python3 tests/qemu.py
```

За наявності локального розпакованого vendor_boot .321 перевірити оригінальну таблицю через `python3 scripts/panel.py /path/to/panel-boe-sycamore-90hz-drv.ko`. Для власного vendor використати `python3 scripts/himax.py /path/to/vendor`. Копіювання потребує --out поза репозиторієм, --build із точним incremental .321 і --sha256 з незалежного еталона. Такий хеш реальної firmware наразі невідомий. Наявність файла не підтверджує версію мікроконтролера. Пропрієтарних модулів, firmware або NVRAM у комплекті немає.

Архів перевіряється через `sha256sum -c SHA256SUMS`. patches/ відносно a92e9c7. kernel-integration.diff відносно окремого дерева Linux відображає дії скриптів, не застосовуйте вдруге. hardware/connsys.patch містить сумарні зміни для оригінального radio.bundle. На наявній збірці 2B використовується новий клон у W/phase2c/clean.

Збережено COPYING і заголовки ліцензій upstream. Код ядра та тести GPL-2.0-only, DTS також BSD-2-Clause. Повідомлення BusyBox у licenses/ архіву, [вихідні коди Ubuntu](https://launchpad.net/ubuntu/+source/busybox/1:1.36.1-6ubuntu3.1).
