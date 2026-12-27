# PulseLinux-Sycamore · Lenovo TB336FU · Phase 3A

**[NO-GO](go-no-go.md)**. Не змінювати стан планшета. [План і запит до Lenovo](physical-test-plan.md). У цьому каталозі немає інсталятора, образів, DA, ключів чи інструмента запису на пристрій.

База 27d0f5f32de5cd7d92704c6de732569dbe2ddf8b, гілка feature/tb336fu-recovery-qualification. Коміт 1b15550 містить первинні докази, c0cd516 додає модель пам’яті. Новий знімок Android доповнює попередні результати Phase 1.5–1.6. Тестування на ПК не кваліфікує обладнання.

- [Інсталятор](software-fix-analysis.md) і [відновлення](recovery-validation.md)
- [Геометрія CSV](partition-geometry.csv), [гіпотеза AVB](partition-analysis.md) та [стан OTA](ota-status.md)
- [Карта пам’яті](runtime-memory-map.md), [методи запуску](boot-method-comparison.md) і [специфікація PoC](first-boot-poc-spec.md)

## Відтворення

Працювати в tb336fu/qualification або в корені розпакованого архіву. Перевірка без пристрою в Linux з Python 3.

```sh
sha256sum -c SHA256SUMS
python3 -B scripts/test_layout.py -v
```

Для сторонньої пропозиції python3 scripts/layout.py proposal.json має завершитися з REJECT. Інспекція наявного каталогу збірок Phase 2D.1 виконується bash scripts/poc.sh "$W" з fdtget. W містить tb336fu_minimal, schema і ram. [Вихід](logs/artifacts.txt). У репозиторії bash tb336fu/scripts/fast.sh включає [тести](logs/tests.txt), [зведення](logs/fast.txt).

Лише статична перевірка на ПК. У PowerShell передати шлях завантаженого файла як параметр scripts/installer.ps1 -File $File. Потрібні Windows PowerShell 5.1 та оригінальні метадані NTFS для адрес джерела. У Linux bash scripts/inspect-setup.sh "$FILE" використовує 7z і перевіряє хеш до читання. Не запускати сам EXE.

Для аналізу .321 потрібні приватні копії дев’яти файлів logs/package.txt з префіксом inspect- у каталозі D. Команда python3 scripts/evidence.py "$D" звіряє SHA-256 і повторно формує CSV з logs/live.txt, logs/topology.txt та історичного logs/factory.txt. Запускати в робочій копії. Для повтору статичного аналізу LK запустити Python 3 з Capstone 5.0.7 і повним шляхом scripts/verify-lk.py з каталогу D, без -O. logs/lk-summary.txt та logs/avb-lengths.txt — витяги попередніх фаз. У звіті використано також tb336fu/hardware і donor/XT2575-4 базового репозиторію.

Збір діагностики необов’язковий. Лише на вже авторизованому єдиному TB336FU у звичайному Android можна повторити adb shell -T sh < scripts/collect.sh та adb shell -T sh < scripts/topology.sh з Bash. Нові журнали тримати приватно до перевірки. Зміна версії чи слота скасовує застосовність висновків. Фільтри можуть пропускати нестандартні формати повідомлень.
