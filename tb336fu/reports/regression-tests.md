# Регресії Phase 2D.1

## Перевірений обсяг

Ubuntu 24.04 у WSL, непривілейований користувач. Перевірено знімок 2D до змін. Виконано повторні конфігурацію, компіляцію init/main.o для трьох ядер, lib/kunit/pulse_test.o для virt, лінкування Image та повторну збірку Himax у development. CONNSYS зібрано в окремому чистому checkout. Після змін Himax ще раз виконано external, Sparse і лінкування модулів. Новий каталог перевірки чистих джерел окремо пройшов fetch із локального кешу, fsck, перевірку патчів і git diff. Для звірки результатів використано окремий каталог із посиланнями на наявні каталоги ядер і новим деревом CONNSYS. Це інкрементальна перевірка, незалежного повного чистого повтору всіх ядер у 2D.1 не було.

| Перевірка | Результат | Доказ у logs/ |
|---|---|---|
| ZIP аудитора | 6/6 SHA-256, CRC пройдено | sha.log, archive.sha256 |
| Незалежні патчі | 3/3 послідовно застосовні на 56b9fb0 | patches.log |
| Власні тести | 7 discovery, 7 memory, 5 thermal, 2 power_graph, 3 Himax, 2 panel | tests.log |
| Негативи QEMU | 13 сценаріїв, включно з раннім виходом, зависанням, panic, KUnit, echo, хибним nonce, неповним рядком | tests.log, mock.log |
| ARM64 virt | Linux, PID 1, KUnit 6/6, оболонка, відповідь AArch64, proc/sysfs ro та свіжий DONE | qemu.log |
| DT | DTC для трьох варіантів. Перевірено схему патча 03 та цільової плати, 239 вузлів, 190 ребер, три негативні зміни | dt.log, patch03-schema.log, edges.tsv, tests.log |
| Модулі | Точні імена, ELF, vermagic, 2 та 7 наборів імпортів. Обидва негативи з порожнім ext завершились помилкою | tests.log, missing-0.log, missing-1.log |
| CONNSYS | 88 коротких RX, 16 масок RXV, межі TX, PFMU guard, відмови створення кожного worker у хостових заглушках під ASan/UBSan | tests.log, radio.log, layout-before.txt, layout-after.txt |
| FORTIFY | 15 → 0 попереджень полів. Залишилися 132 інші | fortify-before.log, fortify-after.log, warnings.csv |
| Графіка | Перевірка хешів перед розпакуванням, softpipe pixel readback, headless Weston і Wayland | graphics-final.log |
| Інструменти | Нове venv з 17 хешованих пакетів, pip check, окремий replay чистих джерел | install-final.log, pristine.log |

Нульовий розмір patch03-schema.log означає відсутність повідомлень dt-validate. Повну перевірку сторонніх плат dtbs_check цього разу не повторювали. Використано раніше створену базу схем і повторну цільову перевірку. Негативні журнали містять очікувані помилки. Обидва режими RADIO перевірено на результатах однієї збірки. У kernel-конфігурації development залишаються непідписані лабораторні модулі. Перевірка не дає дозволу їх завантажувати.

## Повторення

Швидкі перевірки з каталогу tb336fu у звичайному Linux-акаунті з GCC, Clang та Python 3.12.

```bash
bash scripts/fast.sh
python3 tests/audit_inputs.py .
```

Для порівняння передайте tests/audit_inputs.py шлях до каталогу tb336fu, експортованого з 56b9fb0 або c46076d. Для повтору сторонніх патчів використовуйте окремий одноразовий експорт. Потрібен оригінальний архів аудитора. Перед повторенням перевірте checksum його файлів. Файл mock-qemu.sh є синтетичною заміною емулятора, не використовуйте його PATH для реального тесту.

```bash
# З кореня Git. AUDIT містить абсолютний шлях до розпакованого аудиту.
set -eu
(cd "$AUDIT" && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
git archive 56b9fb001797bc7b810d6119684aa552e4632806 tb336fu | tar -x -C "$tmp"
python3 tb336fu/tests/audit_inputs.py "$tmp/tb336fu"
git -C "$tmp" init -q
git -C "$tmp" add tb336fu
for patch in "$AUDIT"/0[123]-*.patch; do
    git -C "$tmp" apply --check "$patch"
    git -C "$tmp" apply "$patch"
    git -C "$tmp" diff --check
done
python3 tb336fu/tests/audit_inputs.py "$tmp/tb336fu"
```

Для стандартної повної збірки в Ubuntu 24.04 x86-64 з CPython 3.12 скористайтеся README-UA.md. Після успішного запуску встановіть W та LOG за його виводом.

```bash
# З каталогу tb336fu
export W LOG
RADIO=0 python3 tests/audit.py
RADIO=1 python3 tests/audit.py
python3 tests/radio_lifecycle.py
python3 scripts/fortify.py
python3 tests/qemu.py
(cd "$W" && sha256sum -c "$LOG/artifacts.sha256")
```

Для ZIP перевіряйте SHA256SUMS з кореня розпакованого каталогу. Порівняння розкладки полів у evidence/layout.py потребує двох розгорнутих дерев та відповідних Kbuild .cmd. R вказує на дерево CONNSYS 2D, A/build/phase2c/clean на дерево 2D.1, результати потрапляють у A/logs. Повтор вимагає наявних шляхів заголовків із відповідних збірок. Це аналіз вихідного коду та локальних двійкових файлів. Фізичні пристрої не потрібні.
