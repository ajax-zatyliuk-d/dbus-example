# D-Bus Task Manager на C

Навчальний приклад IPC через GLib/GIO: окремі клієнт і сервіс на **session bus** користувача, типізовані proxy та skeleton, згенеровані з XML.

Сервіс приймає назву задачі й повертає послідовний ID. Лічильник зберігається в пам'яті та починається з `1` після кожного запуску сервісу. Зберігання задач, автоматичний запуск сервісу й інтеграція з іншими програмами не реалізовані.

## Залежності та збірка на Ubuntu

```sh
sudo apt update
sudo apt install build-essential pkg-config libglib2.0-dev libglib2.0-dev-bin \
  libglib2.0-bin dbus clang-18 clang-format-18 python3

make CC=clang-18
```

Компіляція використовує C11 та прапорці `pkg-config --cflags --libs gio-2.0`. Результат — `service` і `client`. Звичайний `make` використовує системний `cc`; після зміни компілятора використовуйте `make -B CC=clang-18`, щоб перебудувати наявні бінарні файли.

## Генерація з XML

Джерело контракту — [task-manager.xml](./task-manager.xml). Щоб відтворити заголовок **і реалізацію**:

```sh
gdbus-codegen \
  --interface-prefix com.example. \
  --c-namespace Demo \
  --generate-c-code task-dbus \
  task-manager.xml

make CC=clang-18
```

[task-dbus.h](./task-dbus.h) і [task-dbus.c](./task-dbus.c) включені в репозиторій. Їх не редагують вручну: після зміни XML повторюють генерацію та збірку обох процесів. `Demo` задає C-імена, а D-Bus-інтерфейс залишається `com.example.TaskManager`.

Скорочений варіант тієї самої команди генерації — `make generate`.

## Архітектура

| Параметр | Значення |
| --- | --- |
| Bus | Session bus |
| Bus name | `com.example.Tasks` |
| Object path | `/com/example/Tasks` |
| Interface | `com.example.TaskManager` |
| Method | `AddTask(in s title, out u id)` |

`s` — UTF-8 рядок, `u` — 32-бітне беззнакове число.

- [service.c](./service.c) створює skeleton і лічильник, підключає локальний GObject-сигнал `handle-add-task`, експортує інтерфейс у `on_bus_acquired()` та отримує bus name. `GMainLoop` обробляє події; обробник видає ID, збільшує лічильник і надсилає відповідь через `demo_task_manager_complete_add_task()`.
- [client.c](./client.c) перевіряє аргументи, створює proxy для цього імені та шляху й викликає `demo_task_manager_call_add_task_sync()`. При успіху друкує ID; при помилці друкує її в stderr і повертає `1`.

```text
argv[1] → proxy → D-Bus-повідомлення → session bus → skeleton → обробник
клієнтський id ← розпакування відповіді ← session bus ← complete_add_task()
```

Proxy пакує рядок, а skeleton перетворює запит на локальний виклик обробника. `invocation` представляє конкретний вхідний запит і потрібен для відповіді. Адреси `&id` та `&next_id` залишаються у своїх процесах: через шину передаються значення. Повернений клієнтською функцією `gboolean` означає успіх виклику, а ID отримується через `out_id`.

## Запуск і перевірка

У першому терміналі з директорії проєкту:

```sh
./service
```

Дочекайтеся повідомлень про успішний експорт і отримання `com.example.Tasks`. Залиште сервіс працювати. Якщо ім'я зайняте або експорт не вдався, процес повідомить про помилку й завершиться.

У другому терміналі того самого користувача перевірте інтерфейс:

```sh
gdbus introspect --session \
  --dest com.example.Tasks \
  --object-path /com/example/Tasks
```

Виконайте наступну команду **двічі**:

```sh
gdbus call --session \
  --dest com.example.Tasks \
  --object-path /com/example/Tasks \
  --method com.example.TaskManager.AddTask "Read GDBus docs"
```

На щойно запущеному сервісі відповіді — `(uint32 1,)` і `(uint32 2,)`. Тепер викличте C-клієнт:

```sh
./client "Learn D-Bus"
```

Він надрукує `Id of task: 3`, а сервіс — `AddTask: title=Learn D-Bus, id=3`. Кожен наступний виклик збільшує ID, доки працює той самий процес сервісу.

Зупиніть сервіс через `Ctrl+C` **у його терміналі**, потім перевірте помилку:

```sh
./client "Service is stopped"
echo $?
```

Очікується помилка на зразок `ServiceUnknown` та код `1`, без надрукованого ID. Proxy може створитися й за відсутності сервісу; помилка виникає під час виклику методу.

Обидва термінали мають використовувати ту саму session bus. Якщо оточення її не має, відкрийте окрему тестову сесію командою `dbus-run-session -- bash`: запустіть у ній `./service &`, виконайте перевірки та зупиніть сервіс командою `kill "$!"` перед виходом з оболонки. Не використовуйте `sudo` для запуску прикладу.

## Допоміжні команди

```sh
make check                    # перевірка синтаксису, без запуску D-Bus
make test                     # генерація та інтеграційні перевірки на окремій шині
make configure CC=clang-18    # compile_commands.json для редактора
make format                   # форматування власного C-коду через clang-format-18
make format-check             # перевірка форматування без змін файлів
make clean                    # видалення service і client
```

Стиль форматування задано у [.clang-format](./.clang-format). Для VS Code включені налаштування розширення Microsoft C/C++; після `make configure` воно використовує базу команд компіляції. Згенерований код не форматуйте вручну.

Бінарні файли й локальний `compile_commands.json` виключені через [.gitignore](./.gitignore).

## CI

[GitHub Actions](./.github/workflows/ci.yml) запускається на push і pull request, а також вручну. На Ubuntu 24.04 він перевіряє формат через clang-format 18, збирає приклад GCC і Clang 18 з `-Werror` та запускає `make test`.

[Тести](./tests/test_dbus.py) використовують лише стандартну бібліотеку Python і запускаються через `dbus-run-session`, тому не зачіпають користувацьку шину. Вони перевіряють відповідність згенерованих файлів XML, аргументи клієнта, introspection, ID `1 → 2 → 3`, відмову другого сервісу з тим самим ім'ям, помилку без сервісу та скидання лічильника після перезапуску. Локально ті самі перевірки доступні через `make format-check` і `make test`.
